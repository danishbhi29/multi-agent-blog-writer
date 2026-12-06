"""Entry point for running the multi-agent blog writer CLI."""

import time
from typing import Any

from app.config import OUTPUT_FILE, REVIEWER_NODE
from app.service import (
    initial_state,
    list_threads,
    new_thread_id,
    resume_graph,
    run_graph,
    save_final_draft,
)


def prompt_human_decision(draft: str) -> dict[str, Any]:
    """Display the draft and prompt the user to approve or reject with feedback."""
    print("\n" + "=" * 50)
    print(draft)
    print("=" * 50)

    while True:
        choice = input("\nApprove (a) or Reject (r)? ").strip().lower()
        if choice == "a":
            return {"approved": True, "feedback": ""}
        if choice == "r":
            while True:
                feedback = input("Apna feedback likhein: ").strip()
                if feedback:
                    return {"approved": False, "feedback": feedback}
                print("Feedback khali nahi ho sakta. Dobara likhein.")
        print("Invalid input. Sirf 'a' (approve) ya 'r' (reject) likhein.")


def select_run_mode() -> str | None:
    """Let the user resume an unfinished blog or start a new one."""
    unfinished = [t for t in list_threads() if t["pending"]]
    if not unfinished:
        return None

    print("\nUnfinished blogs:")
    for idx, thread in enumerate(unfinished, start=1):
        pending_str = ", ".join(thread["pending"])
        print(f"  {idx}. [{thread['thread_id']}] {thread['topic']} (pending: {pending_str})")

    while True:
        choice = input(
            "\nResume karne ke liye number likhein, ya naya blog ke liye 'n': "
        ).strip().lower()
        if choice == "n":
            return None
        if choice.isdigit():
            idx = int(choice)
            if 1 <= idx <= len(unfinished):
                return unfinished[idx - 1]["thread_id"]
        print("Invalid choice. Number ya 'n' likhein.")


def _print_node_update(node_name: str, update: dict[str, Any]) -> None:
    """Print node completion, duration, and reviewer verdict to the terminal."""
    duration = (update.get("timings") or {}).get(node_name)
    dur_str = f" ({duration:.1f}s)" if duration is not None else ""
    print(f"[{node_name}] kaam khatam{dur_str}")
    if node_name == REVIEWER_NODE:
        if update["approved"]:
            print("   -> Reviewer: APPROVED")
        else:
            print(f"   -> Reviewer: {update['feedback']}")


def run_workflow(initial_input: Any, thread_id: str) -> None:
    """Run or resume the graph stream, handle interrupts, and save the final draft."""
    start_t = time.perf_counter()
    events = run_graph(initial_input, thread_id)
    while True:
        final_state = None
        for event in events:
            if event["type"] == "node":
                _print_node_update(event["node"], event["update"])
            elif event["type"] == "interrupt":
                decision = prompt_human_decision(event["draft"])
                events = resume_graph(decision, thread_id)
                break
            elif event["type"] == "done":
                final_state = event["state"]
        else:
            break

    if final_state is None:
        return

    total_s = time.perf_counter() - start_t
    save_final_draft(final_state["draft"])
    print("\n" + "=" * 50)
    print(final_state["draft"])
    print("=" * 50)
    print(
        f"\nBlog '{OUTPUT_FILE}' mein save ho gaya. Total drafts: {final_state['revisions']}"
    )
    print("\nTimings:")
    for node_name, secs in (final_state.get("timings") or {}).items():
        print(f"  {node_name}: {secs:.2f}s")
    print(f"  TOTAL: {total_s:.2f}s")


def main() -> None:
    """Start a new blog or resume an unfinished one from SQLite checkpoints."""
    resume_tid = select_run_mode()

    if resume_tid:
        print(f"\nResuming thread [{resume_tid}]...")
        run_workflow(None, resume_tid)
        return

    topic = input("Blog ka topic kya hai? ").strip()
    if not topic:
        print("Topic khali hai.")
        return

    thread_id = new_thread_id()
    run_workflow(initial_state(topic), thread_id)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n[Error] {type(e).__name__}: {e}")
