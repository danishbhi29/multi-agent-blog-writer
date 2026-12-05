"""Human-in-the-loop review node: pauses for terminal approval or feedback."""

from langgraph.types import interrupt

from app.state import State


def human_review(state: State):
    """Pause execution to get human approval or revision feedback on the draft."""
    decision = interrupt({"draft": state["draft"]})
    if decision.get("approved"):
        return {"human_approved": True, "feedback": ""}
    return {"human_approved": False, "feedback": decision.get("feedback", "")}
