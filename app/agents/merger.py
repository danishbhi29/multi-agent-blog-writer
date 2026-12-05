"""Merger node: combines parallel research notes into a single summary."""

from app.llm import llm
from app.prompts import build_merger_prompt
from app.state import State


def merger(state: State):
    """Merge all parallel research_notes into state['research'] for the writer."""
    notes_text = "\n\n".join(state["research_notes"])
    prompt = build_merger_prompt(notes_text)
    result = llm.invoke(prompt)
    return {"research": result.content}
