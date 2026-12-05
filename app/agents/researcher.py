"""Researcher agent node: searches the web for topic facts and sources."""

from langchain.agents import create_agent

from app.llm import llm
from app.prompts import build_researcher_user_prompt, get_researcher_system_prompt
from app.state import State
from app.tools import TOOLS

research_agent = create_agent(
    model=llm,
    tools=TOOLS,
    system_prompt=get_researcher_system_prompt(),
)


def researcher(state: State):
    """Run web research on the topic and log each search query executed."""
    result = research_agent.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": build_researcher_user_prompt(state["topic"]),
                }
            ]
        }
    )

    # Dikhao ke agent ne kya kya search kiya (ye uska apna faisla tha)
    for msg in result["messages"]:
        for call in getattr(msg, "tool_calls", None) or []:
            print(f"   [search] {call['args'].get('query')}")

    return {"research": result["messages"][-1].content}
