"""Shared service layer for running, resuming, and listing blog writer threads.it connect streamlit ui with graph """

from collections.abc import Iterator
import time
from typing import Any
from uuid import uuid4

from langgraph.types import Command

from app.config import OUTPUT_FILE
from app.graph import checkpointer as default_checkpointer
from app.graph import graph as default_graph
from app.timing import TimingCallback


def new_thread_id() -> str:
    """Generate a short unique thread ID."""
    return uuid4().hex[:8]


def make_config(thread_id: str) -> dict[str, dict[str, str]]:
    """Build a LangGraph runnable config for the given thread ID."""
    return {"configurable": {"thread_id": thread_id}}


def initial_state(topic: str) -> dict[str, Any]:
    """Build the initial workflow state for a new blog topic."""
    return {
        "topic": topic,
        "research_notes": [],
        "research": "",
        "draft": "",
        "feedback": "",
        "approved": False,
        "human_approved": False,
        "revisions": 0,
        "timings": {},
    }


def list_threads(
    graph_obj: Any = default_graph,
    checkpointer_obj: Any = default_checkpointer,
) -> list[dict[str, Any]]:
    """Return metadata for all threads stored in the SQLite checkpointer."""
    seen: set[str] = set()
    thread_ids: list[str] = []
    # Collect thread IDs first before calling get_state() to avoid SqliteSaver lock contention.
    for item in checkpointer_obj.list(None):
        tid = item.config.get("configurable", {}).get("thread_id")
        if tid and tid not in seen:
            seen.add(tid)
            thread_ids.append(tid)

    threads: list[dict[str, Any]] = []
    for tid in thread_ids:
        state = graph_obj.get_state(make_config(tid))
        values = state.values or {}
        pending = tuple(state.next)
        finished = (not pending) and bool(values.get("draft"))
        threads.append(
            {
                "thread_id": tid,
                "topic": values.get("topic", "(unknown topic)"),
                "pending": pending,
                "finished": finished,
            }
        )
    return threads


def get_thread_state(
    thread_id: str,
    graph_obj: Any = default_graph,
) -> dict[str, Any]:
    """Return the current state values dict for a given thread ID."""
    return graph_obj.get_state(make_config(thread_id)).values or {}


def run_graph(
    graph_input: Any,
    thread_id: str,
    graph_obj: Any = default_graph,
) -> Iterator[dict[str, Any]]:
    """Stream graph execution and yield node, interrupt, or done events."""
    start_t = time.perf_counter()
    config: dict[str, Any] = {
        **make_config(thread_id),
        "callbacks": [TimingCallback()],
    }
    for step in graph_obj.stream(graph_input, config, stream_mode="updates"):
        if "__interrupt__" in step:
            draft = step["__interrupt__"][0].value["draft"]
            yield {"type": "interrupt", "draft": draft}
            return

        elapsed_s = round(time.perf_counter() - start_t, 1)
        for node_name, update in step.items():
            yield {
                "type": "node",
                "node": node_name,
                "update": update,
                "elapsed_s": elapsed_s,
            }

    final_state = get_thread_state(thread_id, graph_obj=graph_obj)
    total_s = round(time.perf_counter() - start_t, 2)
    yield {"type": "done", "state": final_state, "total_s": total_s}


def resume_graph(
    decision: dict[str, Any],
    thread_id: str,
    graph_obj: Any = default_graph,
) -> Iterator[dict[str, Any]]:
    """Resume an interrupted thread with the human decision."""
    yield from run_graph(Command(resume=decision), thread_id, graph_obj=graph_obj)


def save_final_draft(draft: str) -> None:
    """Write the final approved blog draft to OUTPUT_FILE."""
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(draft)


def delete_thread(
    thread_id: str,
    checkpointer_obj: Any = default_checkpointer,
) -> None:
    """Delete all checkpoint data for a thread from the SQLite checkpointer."""
    checkpointer_obj.delete_thread(thread_id)
