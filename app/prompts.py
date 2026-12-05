""" 1. Puri File ka Purpose
  app/prompts.py mein poore project ke saare prompts ek jagah rakhe gaye hain. Iska faida yeh hai ke agents ke code
  (app/agents/researcher.py, app/agents/writer.py, app/agents/reviewer.py) ke andar koi lamba prompt text nahi hota —
  agar kabhi prompt tune karna ho, to sirf isi file ko edit karna parta hai."""

from datetime import date


def get_researcher_system_prompt() -> str:
    """Return the researcher system prompt including today's ISO date."""
    return (
        f"Aaj ki tareekh {date.today().isoformat()} hai. "
        "Tum ek researcher ho. Diye gaye topic ke baare mein internet search karo. "
        "Zaroorat ho to alag alag queries se 2-3 baar search karo. "
        "Aakhir mein 6 important, accurate points likho aur har point ke saath "
        "source ka URL likho. Sirf wohi likho jo search results mein mila."
    )


def build_researcher_user_prompt(topic: str) -> str:
    """Return the user message passed to the researcher agent."""
    return f"Topic: {topic}"


def build_writer_first_draft_prompt(topic: str, research: str) -> str:
    """Return the prompt for generating the initial blog draft."""
    return (
        f"Topic: {topic}\n\n"
        f"Research points:\n{research}\n\n"
        "In points se ek dilchasp blog likho (title, intro, 3-4 sections, conclusion). "
        "Markdown format use karo. Sirf blog do."
    )


def build_writer_revision_prompt(
    topic: str, research: str, draft: str, feedback: str
) -> str:
    """Return the prompt for revising an existing draft based on feedback."""
    return (
        f"Topic: {topic}\n\n"
        f"Research points:\n{research}\n\n"
        f"Purana draft:\n{draft}\n\n"
        f"Reviewer ki feedback:\n{feedback}\n\n"
        "Feedback ke mutabiq blog ko behtar karke dobara likho. "
        "Sirf final blog do."
    )


def build_reviewer_prompt(draft: str) -> str:
    """Return the prompt for reviewing a blog draft."""
    return (
        f"Ye blog check karo:\n\n{draft}\n\n"
        "Dekho: kya structure theek hai, kya baat saaf hai, kya koi ghalti ya kamzori hai?\n"
        "Agar blog achha hai to sirf ek lafz likho: APPROVED\n"
        "Agar behtari chahiye to likho: REVISE: <2-3 lines mein kya theek karna hai>"
    )
