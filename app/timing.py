"""Timing instrumentation for LangGraph nodes, LLM calls, and tool calls."""

from collections.abc import Callable
from datetime import datetime
import threading
import time
from typing import Any
from uuid import UUID

from langchain_core.callbacks import BaseCallbackHandler

from app.config import SLOW_LLM_THRESHOLD_S, TIMING_LOG_FILE

_log_lock = threading.Lock()


def _write_timing_log(kind: str, name: str, duration_s: float, input_chars: int) -> None:
    """Append a single timing record to timing.log in a thread-safe manner."""
    ts = datetime.now().strftime("%H:%M:%S")
    line = f"{ts} | {kind} | {name} | {duration_s:.2f} | {input_chars}\n"
    with _log_lock:
        with open(TIMING_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line)


class TimingCallback(BaseCallbackHandler):
    """LangChain callback handler that records LLM and tool call durations."""

    def __init__(self) -> None:
        super().__init__()
        self._starts: dict[UUID, tuple[str, float, int]] = {}
        self._lock = threading.Lock()

    def _record_start(self, run_id: UUID, name: str, input_chars: int) -> None:
        """Store start timestamp and input size for a run_id."""
        with self._lock:
            self._starts[run_id] = (name, time.perf_counter(), input_chars)

    def _record_end(self, run_id: UUID, kind: str) -> None:
        """Compute duration, write timing.log, and warn on slow LLM calls."""
        with self._lock:
            entry = self._starts.pop(run_id, None)
        if entry is None:
            return
        name, start_t, input_chars = entry
        duration_s = round(time.perf_counter() - start_t, 2)
        _write_timing_log(kind, name, duration_s, input_chars)
        if kind == "llm" and duration_s > SLOW_LLM_THRESHOLD_S:
            print(f"[slow] {name} took {duration_s:.1f}s (input {input_chars} chars)")

    def on_chat_model_start(
        self,
        serialized: dict[str, Any],
        messages: list[list[Any]],
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        """Record start of a chat model call."""
        name = serialized.get("id", ["chat_model"])[-1]
        chars = sum(len(str(getattr(m, "content", ""))) for batch in messages for m in batch)
        self._record_start(run_id, name, chars)

    def on_llm_start(
        self,
        serialized: dict[str, Any],
        prompts: list[str],
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        """Record start of a text LLM call."""
        name = serialized.get("id", ["llm"])[-1]
        chars = sum(len(p) for p in prompts)
        self._record_start(run_id, name, chars)

    def on_llm_end(self, response: Any, *, run_id: UUID, **kwargs: Any) -> None:
        """Record completion of an LLM call."""
        self._record_end(run_id, "llm")

    def on_llm_error(self, error: BaseException, *, run_id: UUID, **kwargs: Any) -> None:
        """Record failed LLM call."""
        self._record_end(run_id, "llm")

    def on_tool_start(
        self,
        serialized: dict[str, Any],
        input_str: str,
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        """Record start of a tool call."""
        name = serialized.get("name", "tool")
        self._record_start(run_id, name, len(str(input_str)))

    def on_tool_end(self, output: Any, *, run_id: UUID, **kwargs: Any) -> None:
        """Record completion of a tool call."""
        self._record_end(run_id, "tool")

    def on_tool_error(self, error: BaseException, *, run_id: UUID, **kwargs: Any) -> None:
        """Record failed tool call."""
        self._record_end(run_id, "tool")


def timed_node(name: str, fn: Callable[[Any], dict[str, Any]]) -> Callable[[Any], dict[str, Any]]:
    """Wrap a LangGraph node function to measure its execution time."""

    def wrapper(state: Any) -> dict[str, Any]:
        start_t = time.perf_counter()
        update = fn(state) or {}
        duration_s = round(time.perf_counter() - start_t, 2)
        _write_timing_log("node", name, duration_s, 0)
        return {**update, "timings": {name: duration_s}}

    return wrapper
