"""Streamlit web UI for the multi-agent blog writer."""

from collections.abc import Iterator
from typing import Any

import streamlit as st

from app.config import DOWNLOAD_FILE_NAME, PAGE_TITLE, REVIEWER_NODE
from app.service import (
    delete_thread,
    get_thread_state,
    initial_state,
    list_threads,
    new_thread_id,
    resume_graph,
    run_graph,
    save_final_draft,
)

st.set_page_config(page_title=PAGE_TITLE, layout="wide")


@st.cache_resource
def get_graph_resources() -> tuple[Any, Any]:
    """Load and cache the compiled LangGraph and SQLite checkpointer."""
    from app.graph import checkpointer, graph

    return graph, checkpointer


def init_session_state() -> None:
    """Initialize required Streamlit session_state keys."""
    defaults: dict[str, Any] = {
        "thread_id": None,
        "phase": "idle",
        "draft": "",
        "final_state": None,
        "progress_log": [],
        "pending_delete": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def reset_session() -> None:
    """Reset session_state to start a fresh blog."""
    st.session_state.thread_id = None
    st.session_state.phase = "idle"
    st.session_state.draft = ""
    st.session_state.final_state = None
    st.session_state.progress_log = []
    st.session_state.pending_delete = None


def _format_node_event(
    node_name: str, update: dict[str, Any], elapsed_s: float
) -> str:
    """Format a node update event into a readable progress line with elapsed time."""
    if node_name == REVIEWER_NODE:
        verdict = "APPROVED" if update.get("approved") else update.get("feedback", "")
        return f"**{node_name}** finished (+{elapsed_s:.0f}s) — Reviewer: {verdict}"
    return f"**{node_name}** finished (+{elapsed_s:.0f}s)"


def handle_events(events: Iterator[dict[str, Any]]) -> None:
    """Consume graph events inside st.status and transition UI phase."""
    try:
        with st.status("Working...", expanded=True) as status:
            for event in events:
                if event["type"] == "node":
                    line = _format_node_event(
                        event["node"], event["update"], event.get("elapsed_s", 0.0)
                    )
                    st.session_state.progress_log.append(line)
                    st.write(line)
                elif event["type"] == "interrupt":
                    status.update(label="Awaiting human approval", state="complete")
                    st.session_state.draft = event["draft"]
                    st.session_state.phase = "awaiting_approval"
                    st.rerun()
                elif event["type"] == "done":
                    status.update(label="Blog complete!", state="complete")
                    final_state = event["state"]
                    st.session_state.final_state = final_state
                    st.session_state.draft = final_state.get("draft", "")
                    st.session_state.phase = "done"
                    save_final_draft(st.session_state.draft)
                    st.rerun()
    except Exception as e:
        st.error(f"{type(e).__name__}: {e}")


def _handle_delete_confirm(tid: str, checkpointer_obj: Any) -> None:
    """Render Yes/No confirmation for deleting a thread."""
    st.caption("Delete this blog?")
    c_yes, c_no = st.columns(2)
    if c_yes.button("Yes", key=f"confirm_yes_{tid}", use_container_width=True):
        try:
            delete_thread(tid, checkpointer_obj=checkpointer_obj)
            st.session_state.pending_delete = None
            if st.session_state.thread_id == tid:
                reset_session()
            st.rerun()
        except Exception as e:
            st.error(f"{type(e).__name__}: {e}")
    if c_no.button("No", key=f"confirm_no_{tid}", use_container_width=True):
        st.session_state.pending_delete = None
        st.rerun()


def render_thread_row(
    thread: dict[str, Any],
    graph_obj: Any,
    checkpointer_obj: Any,
    is_unfinished: bool,
) -> None:
    """Render a single sidebar thread row with open/resume and delete buttons."""
    tid = thread["thread_id"]
    label = f"{thread['topic']} ({tid})"
    btn_text = f"Resume: {label}" if is_unfinished else label
    btn_key = f"resume_{tid}" if is_unfinished else f"view_{tid}"

    col_open, col_del = st.columns([5, 1])
    if col_open.button(btn_text, key=btn_key, use_container_width=True):
        if is_unfinished:
            st.session_state.thread_id = tid
            st.session_state.progress_log = []
            handle_events(run_graph(None, tid, graph_obj=graph_obj))
        else:
            state_values = get_thread_state(tid, graph_obj=graph_obj)
            st.session_state.thread_id = tid
            st.session_state.final_state = state_values
            st.session_state.draft = state_values.get("draft", "")
            st.session_state.phase = "done"
            st.rerun()
    if col_del.button("🗑", key=f"del_{tid}", help="Delete blog"):
        st.session_state.pending_delete = tid
        st.rerun()
    if st.session_state.pending_delete == tid:
        _handle_delete_confirm(tid, checkpointer_obj)


def render_sidebar(graph_obj: Any, checkpointer_obj: Any) -> None:
    """Render sidebar with New blog button, unfinished, and finished blogs."""
    with st.sidebar:
        if st.button("New blog", use_container_width=True):
            reset_session()
            st.rerun()

        threads = list_threads(graph_obj=graph_obj, checkpointer_obj=checkpointer_obj)
        unfinished = [t for t in threads if t["pending"]]
        finished = [t for t in threads if t["finished"]]

        st.subheader("Unfinished blogs")
        if not unfinished:
            st.caption("No unfinished blogs.")
        for t in unfinished:
            render_thread_row(t, graph_obj, checkpointer_obj, is_unfinished=True)

        st.subheader("Finished blogs")
        if not finished:
            st.caption("No finished blogs.")
        for t in finished:
            render_thread_row(t, graph_obj, checkpointer_obj, is_unfinished=False)


def render_start(graph_obj: Any) -> None:
    """Render the topic input and Start button."""
    topic = st.text_input("Blog topic", placeholder="e.g. agentic ai in 2026")
    if st.button("Start", type="primary"):
        if not topic.strip():
            st.warning("Please enter a blog topic.")
            return
        tid = new_thread_id()
        st.session_state.thread_id = tid
        st.session_state.progress_log = []
        handle_events(
            run_graph(initial_state(topic.strip()), tid, graph_obj=graph_obj)
        )


def render_approval(graph_obj: Any) -> None:
    """Render the draft for human review with Approve and Reject controls."""
    st.subheader("Human Review")
    st.markdown(st.session_state.draft)
    st.divider()

    col1, col2 = st.columns([1, 3])
    with col1:
        if st.button("Approve", type="primary"):
            decision = {"approved": True, "feedback": ""}
            events = resume_graph(
                decision, st.session_state.thread_id, graph_obj=graph_obj
            )
            handle_events(events)

    with col2:
        feedback = st.text_area("Feedback (required to reject)")
        if st.button("Reject and rewrite"):
            if not feedback.strip():
                st.warning("Feedback cannot be empty.")
                return
            decision = {"approved": False, "feedback": feedback.strip()}
            events = resume_graph(
                decision, st.session_state.thread_id, graph_obj=graph_obj
            )
            handle_events(events)


def render_done() -> None:
    """Render the final approved blog, timing breakdown, and download button."""
    st.subheader("Final Blog")
    st.markdown(st.session_state.draft)
    st.download_button(
        label="Download as .md",
        data=st.session_state.draft,
        file_name=DOWNLOAD_FILE_NAME,
        mime="text/markdown",
    )
    timings = (st.session_state.final_state or {}).get("timings") or {}
    if timings:
        st.subheader("Timings")
        research_nodes = ("news_researcher", "technical_researcher", "examples_researcher")
        research_wall = max((timings.get(n, 0.0) for n in research_nodes), default=0.0)
        research_total = round(research_wall + timings.get("merger", 0.0), 2)
        rows = [{"node": k, "seconds": v} for k, v in timings.items()]
        rows.append({"node": "RESEARCH (parallel + merger)", "seconds": research_total})
        rows.append({"node": "TOTAL (sum)", "seconds": round(sum(timings.values()), 2)})
        st.table(rows)


def main() -> None:
    """Run the Streamlit application."""
    init_session_state()
    graph_obj, checkpointer_obj = get_graph_resources()
    st.title(PAGE_TITLE)
    render_sidebar(graph_obj, checkpointer_obj)

    phase = st.session_state.phase
    if phase == "idle":
        render_start(graph_obj)
    elif phase == "awaiting_approval":
        render_approval(graph_obj)
    elif phase == "done":
        render_done()


main()
