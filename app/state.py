"""poore workflow ka shared data structure define karta hai. Socho yeh ek "shared dabba" (dictionary) hai jo
  Researcher → Writer → Reviewer ke beech ghoomta hai, aur har agent ismein apna hissa parhta aur update karta hai."""

import operator
from typing import Annotated, TypedDict


class State(TypedDict):
    """Shared state passed across researcher, writer, and reviewer nodes."""

    topic: str       # blog ka topic
    # Reducer appends each parallel researcher's note without overwriting.
    research_notes: Annotated[list[str], operator.add]
    research: str    # Merger ke combined points
    draft: str       # Writer ka blog
    feedback: str    # Reviewer ki raaye (khali = koi issue nahi)
    approved: bool   # Reviewer ne manzoor kiya?
    human_approved: bool  # Human ne manzoor kiya?
    revisions: int   # Writer kitni baar likh chuka  Counter jo har writer run par +1 hota hai.
    timings: Annotated[dict[str, float], operator.or_]
