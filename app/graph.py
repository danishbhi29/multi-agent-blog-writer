"""LangGraph wiring for the researcher -> writer -> reviewer workflow.ider ham gaph banaty hn"""

from langgraph.graph import END, START, StateGraph

from app.agents.researcher import researcher
from app.agents.reviewer import reviewer
from app.agents.writer import writer
from app.config import MAX_REVISIONS
from app.state import State


def route_after_review(state: State):
    """Decide whether to finish or loop back to the writer after review."""
    if state["approved"]:
        return END
    if state["revisions"] > MAX_REVISIONS:  # limit khatam, loop band
        return END
    return "writer"


def build_graph():
    """Build and compile the multi-agent blog writer graph."""
    builder = StateGraph(State)
    builder.add_node("researcher", researcher)
    builder.add_node("writer", writer)
    builder.add_node("reviewer", reviewer)

    builder.add_edge(START, "researcher")
    builder.add_edge("researcher", "writer")
    builder.add_edge("writer", "reviewer")
    builder.add_conditional_edges("reviewer", route_after_review, ["writer", END])

    return builder.compile()


graph = build_graph()
