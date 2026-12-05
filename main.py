"""Entry point for running the multi-agent blog writer CLI."""

from uuid import uuid4

from langgraph.types import Command

from app.config import OUTPUT_FILE
from app.graph import checkpointer, graph


def get_unfinished_threads():
    """Return a list of (thread_id, topic, pending_nodes) for unfinished runs."""
    seen = set()
    thread_ids = []
    # Collect thread IDs first before calling graph.get_state() to avoid SqliteSaver lock contention.
    for item in checkpointer.list(None):
        tid = item.config.get("configurable", {}).get("thread_id")
        if tid and tid not in seen:
            seen.add(tid)
            thread_ids.append(tid)

    unfinished = []
    for tid in thread_ids:
        state = graph.get_state({"configurable": {"thread_id": tid}})
        if state.next:
            topic = state.values.get("topic", "(unknown topic)")
            unfinished.append((tid, topic, state.next))
    return unfinished


def prompt_human_decision(draft: str) -> dict:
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


def select_run_mode():
    """Let the user resume an unfinished blog or start a new one."""
    unfinished = get_unfinished_threads()
    if not unfinished:
        return None

    print("\nUnfinished blogs:")
    for idx, (tid, topic, pending) in enumerate(unfinished, start=1):
        pending_str = ", ".join(pending)
        print(f"  {idx}. [{tid}] {topic} (pending: {pending_str})")

    while True:
        choice = input("\nResume karne ke liye number likhein, ya naya blog ke liye 'n': ").strip().lower()
        if choice == "n":
            return None
        if choice.isdigit():
            idx = int(choice)
            if 1 <= idx <= len(unfinished):
                return unfinished[idx - 1][0]
        print("Invalid choice. Number ya 'n' likhein.")


def run_workflow(initial_input, config: dict):
    """Run or resume the graph stream, handle interrupts, and save the final draft."""
    current_input = initial_input
    while True:
        interrupted = False
        # stream_mode="updates": har node ke baad kya badla wo dikhata hai
        for step in graph.stream(current_input, config, stream_mode="updates"):
            if "__interrupt__" in step:
                draft = step["__interrupt__"][0].value["draft"]
                decision = prompt_human_decision(draft)
                current_input = Command(resume=decision)
                interrupted = True
                break

            for node_name, update in step.items():
                print(f"[{node_name}] kaam khatam")
                if node_name == "reviewer":
                    if update["approved"]:
                        print("   -> Reviewer: APPROVED")
                    else:
                        print(f"   -> Reviewer: {update['feedback']}")

        if not interrupted:
            break

    final_state = graph.get_state(config).values

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(final_state["draft"])

    print("\n" + "=" * 50)
    print(final_state["draft"])
    print("=" * 50)
    print(
        f"\nBlog '{OUTPUT_FILE}' mein save ho gaya. Total drafts: {final_state['revisions']}"
    )


def main():
    """Start a new blog or resume an unfinished one from SQLite checkpoints."""
    resume_tid = select_run_mode()

    if resume_tid:
        print(f"\nResuming thread [{resume_tid}]...")
        config = {"configurable": {"thread_id": resume_tid}}
        run_workflow(None, config)
        return

    topic = input("Blog ka topic kya hai? ").strip()
    if not topic:
        print("Topic khali hai.")
        return

    config = {"configurable": {"thread_id": uuid4().hex[:8]}}
    initial_state = {
        "topic": topic,
        "research_notes": [],
        "research": "",
        "draft": "",
        "feedback": "",
        "approved": False,
        "human_approved": False,
        "revisions": 0,
    }
    run_workflow(initial_state, config)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n[Error] {type(e).__name__}: {e}")
