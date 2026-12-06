"""Merger node: combines parallel research notes into a single summary."""

from app.config import MERGER_NOTE_MAX_CHARS
from app.llm import llm
from app.prompts import build_merger_prompt
from app.state import State


def merger(state: State):
    """Merge all parallel research_notes into state['research'] for the writer."""
    truncated_notes = [note[:MERGER_NOTE_MAX_CHARS] for note in state["research_notes"]]
    notes_text = "\n\n".join(truncated_notes)
    prompt = build_merger_prompt(notes_text)
    result = llm.invoke(prompt)
    return {"research": result.content}
