"""Entry point for running the multi-agent blog writer CLI.The main purpose of the file is to just 
take input run graph and save and print the output"""

from app.config import OUTPUT_FILE
from app.graph import graph


def main():
    """Prompt for a blog topic, run the workflow graph, and save the output."""
    topic = input("Topic of blog ? :  ").strip()
    if not topic:
        print("Topic khali hai.")
        return

# state ko update kr raha topic sy
    state = {
        "topic": topic,
        "research": "",
        "draft": "",
        "feedback": "",
        "approved": False,
        "revisions": 0,
    }

    # stream_mode="updates": har node ke baad kya badla wo dikhata hai
    for step in graph.stream(state, stream_mode="updates"):
        for node_name, update in step.items():
            print(f"[{node_name}] kaam khatam")
            state.update(update)
            if node_name == "reviewer":
                if update["approved"]:
                    print("   -> Reviewer: APPROVED")
                else:
                    print(f"   -> Reviewer: {update['feedback']}")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(state["draft"])

    print("\n" + "=" * 50)
    print(state["draft"])
    print("=" * 50)
    print(f"\nBlog '{OUTPUT_FILE}' mein save ho gaya. Total drafts: {state['revisions']}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n[Error] {type(e).__name__}: {e}")
