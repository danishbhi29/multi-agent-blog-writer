"""Writer agent node: drafts the blog post and revises it from feedback."""

from app.llm import llm
from app.prompts import build_writer_first_draft_prompt, build_writer_revision_prompt
from app.state import State


def writer(state: State):
    """Generate the initial blog draft or revise it using reviewer feedback."""
    if state.get("feedback"):
        # Reviewer ne ghalti nikali hai: purana draft + feedback de kar dobara likhwao
        prompt = build_writer_revision_prompt(
            topic=state["topic"],
            research=state["research"],
            draft=state["draft"],
            feedback=state["feedback"],
        )
    else:
        prompt = build_writer_first_draft_prompt(
            topic=state["topic"],
            research=state["research"],
        )

    result = llm.invoke(prompt)
    return {"draft": result.content, "revisions": state["revisions"] + 1}
