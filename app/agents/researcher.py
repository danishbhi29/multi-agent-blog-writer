"""Parallel researcher agent factory and angle-specific researcher nodes."""

from langchain.agents import create_agent
from langgraph.errors import GraphRecursionError

from app.config import RESEARCHER_RECURSION_LIMIT
from app.llm import llm
from app.prompts import build_researcher_user_prompt, get_researcher_system_prompt
from app.state import State
from app.tools import TOOLS


def make_researcher(angle_name: str, system_prompt: str):
    """Factory that builds a tool-calling researcher node for a single angle."""
    agent = create_agent(
        model=llm,
        tools=TOOLS,
        system_prompt=system_prompt,
    )

    def researcher_node(state: State):
        """Run web research for this angle and append its note to research_notes."""
        try:
            result = agent.invoke(
                {
                    "messages": [
                        {
                            "role": "user",
                            "content": build_researcher_user_prompt(state["topic"]),
                        }
                    ]
                },
                config={"recursion_limit": RESEARCHER_RECURSION_LIMIT},
            )
            for msg in result["messages"]:
                for call in getattr(msg, "tool_calls", None) or []:
                    print(f"   [search][{angle_name}] {call['args'].get('query')}")
            final_text = result["messages"][-1].content
            return {"research_notes": [f"## {angle_name}\n{final_text}"]}
        except GraphRecursionError:
            return {
                "research_notes": [
                    f"## {angle_name}\n(research incomplete)"
                ]
            }
        except Exception as e:
            return {
                "research_notes": [
                    f"## {angle_name}\n(research failed: {type(e).__name__})"
                ]
            }

    return researcher_node


news_researcher = make_researcher("news", get_researcher_system_prompt("news"))
technical_researcher = make_researcher(
    "technical", get_researcher_system_prompt("technical")
)
examples_researcher = make_researcher(
    "examples", get_researcher_system_prompt("examples")
)
