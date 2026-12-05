"""LangGraph wiring for the researcher -> writer -> reviewer workflow.ider ham gaph banaty hn"""

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from app.agents.human_review import human_review
from app.agents.researcher import researcher
from app.agents.reviewer import reviewer
from app.agents.writer import writer
from app.config import MAX_REVISIONS
from app.state import State


def route_after_review(state: State):
    """Route to writer if not approved within revision limit, else to human_review."""
    if not state["approved"] and state["revisions"] <= MAX_REVISIONS:
        return "writer"
    return "human_review"


def route_after_human(state: State):
    """Route to END if human approved, otherwise back to writer with feedback."""
    if state["human_approved"]:
        return END
    return "writer"


def build_graph():
    """Build and compile the multi-agent blog writer graph."""
    builder = StateGraph(State)
    builder.add_node("researcher", researcher)
    builder.add_node("writer", writer)
    builder.add_node("reviewer", reviewer)
    builder.add_node("human_review", human_review)

    builder.add_edge(START, "researcher")
    builder.add_edge("researcher", "writer")
    builder.add_edge("writer", "reviewer")
    builder.add_conditional_edges(
        "reviewer", route_after_review, ["writer", "human_review"]
    )
    builder.add_conditional_edges(
        "human_review", route_after_human, ["writer", END]
    )

    return builder.compile(checkpointer=InMemorySaver())


graph = build_graph()
