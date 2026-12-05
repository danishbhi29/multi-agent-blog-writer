"""Reviewer agent node: evaluates the draft and returns approval or feedback."""

from app.llm import llm
from app.prompts import build_reviewer_prompt
from app.state import State


def reviewer(state: State):
    """Check the draft quality and set approved status and feedback."""
    prompt = build_reviewer_prompt(state["draft"])
    verdict = llm.invoke(prompt).content.strip()
    approved = verdict.upper().startswith("APPROVED")
    return {"approved": approved, "feedback": "" if approved else verdict}
