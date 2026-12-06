"""Shared ChatOpenAI LLM client configuration."""

from langchain_openai import ChatOpenAI

from app.config import BASE_URL, MAX_RETRIES, MODEL_NAME, SUBQ_API_KEY, TEMPERATURE, TIMEOUT


def get_llm() -> ChatOpenAI:
    """Create and return the configured ChatOpenAI instance."""
    return ChatOpenAI(
        model=MODEL_NAME,
        api_key=SUBQ_API_KEY,
        base_url=BASE_URL,
        temperature=TEMPERATURE,
        timeout=TIMEOUT,
        max_retries=MAX_RETRIES,
    )


llm = get_llm()
