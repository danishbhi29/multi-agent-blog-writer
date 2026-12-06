"""LangGraph wiring for the researcher -> writer -> reviewer workflow.ider ham gaph banaty hn"""

import sqlite3

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

from app.agents.human_review import human_review
from app.agents.merger import merger
from app.agents.researcher import (
    examples_researcher,
    news_researcher,
    technical_researcher,
)
from app.agents.reviewer import reviewer
from app.agents.writer import writer
from app.config import CHECKPOINT_DB, MAX_REVISIONS
from app.state import State
from app.timing import timed_node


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


conn = sqlite3.connect(CHECKPOINT_DB, check_same_thread=False)
checkpointer = SqliteSaver(conn)


def build_graph():
    """Build and compile the multi-agent blog writer graph."""
    builder = StateGraph(State)
    builder.add_node("news_researcher", timed_node("news_researcher", news_researcher))
    builder.add_node("technical_researcher", timed_node("technical_researcher", technical_researcher))
    builder.add_node("examples_researcher", timed_node("examples_researcher", examples_researcher))
    builder.add_node("merger", timed_node("merger", merger))
    builder.add_node("writer", timed_node("writer", writer))
    builder.add_node("reviewer", timed_node("reviewer", reviewer))
    builder.add_node("human_review", human_review)

    # Fan-out: run all 3 researchers in parallel from START.
    builder.add_edge(START, "news_researcher")
    builder.add_edge(START, "technical_researcher")
    builder.add_edge(START, "examples_researcher")

    # Fan-in: wait for all 3 researchers to finish before running merger once.
    builder.add_edge(
        ["news_researcher", "technical_researcher", "examples_researcher"],
        "merger",
    )
    builder.add_edge("merger", "writer")
    builder.add_edge("writer", "reviewer")
    builder.add_conditional_edges(
        "reviewer", route_after_review, ["writer", "human_review"]
    )
    builder.add_conditional_edges(
        "human_review", route_after_human, ["writer", END]
    )

    return builder.compile(checkpointer=checkpointer)


graph = build_graph()
