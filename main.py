"""Entry point for running the multi-agent blog writer CLI."""

from langgraph.types import Command

from app.config import OUTPUT_FILE
from app.graph import graph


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


def main():
    """Prompt for a blog topic, run the workflow graph, and save the output."""
    topic = input("Blog ka topic kya hai? ").strip()
    if not topic:
        print("Topic khali hai.")
        return

    config = {"configurable": {"thread_id": "blog-1"}}
    current_input = {
        "topic": topic,
        "research": "",
        "draft": "",
        "feedback": "",
        "approved": False,
        "human_approved": False,
        "revisions": 0,
    }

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


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n[Error] {type(e).__name__}: {e}")
