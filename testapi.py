"""
apitest.py - SubQ API ko LangChain ke zariye test karne wala chatbot.

Setup:
    pip install langchain-openai langchain-core python-dotenv

Isi folder mein ".env" naam ki file banao aur ye ek line likho:
    SUBQ_API_KEY=tumhari-key

Chalane ka tareeqa:
    python apitest.py

Commands (chat ke andar):
    /exit  ya  /quit  -> program band
    /clear            -> purani baat cheet bhool jao (naya chat)
"""

import os
import sys

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

load_dotenv()  # .env file se SUBQ_API_KEY load karta hai

# ---------------- Settings (yahan se badlo) ----------------
MODEL_NAME = "subq-savant-1.4"
BASE_URL = "https://api.subq.ai/v1"
SYSTEM_PROMPT = "You are a helpful assistant. Reply in the same language the user writes in."
TEMPERATURE = 1
# -----------------------------------------------------------


def build_llm() -> ChatOpenAI:
    api_key = os.getenv("SUBQ_API_KEY")
    if not api_key:
        print("Error: SUBQ_API_KEY set nahi hai.")
        print("Pehle environment variable set karo (file ke upar tareeqa likha hai).")
        sys.exit(1)

    return ChatOpenAI(
        model=MODEL_NAME,
        api_key=api_key,
        base_url=BASE_URL,
        temperature=TEMPERATURE,
        timeout=60,
        max_retries=1,
    )


def main() -> None:
    llm = build_llm()
    history = [SystemMessage(content=SYSTEM_PROMPT)]

    print(f"SubQ chatbot ready (model: {MODEL_NAME})")
    print("Commands: /exit band karne ke liye, /clear naya chat shuru karne ke liye\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break

        if not user_input:
            continue

        command = user_input.lower()
        if command in ("/exit", "/quit"):
            print("Bye!")
            break
        if command == "/clear":
            history = [SystemMessage(content=SYSTEM_PROMPT)]
            print("Chat clear ho gaya.\n")
            continue

        history.append(HumanMessage(content=user_input))

        try:
            print("Bot: ", end="", flush=True)
            reply = ""
            for chunk in llm.stream(history):
                text = chunk.content or ""
                reply += text
                print(text, end="", flush=True)
            print("\n")
            history.append(AIMessage(content=reply))
        except Exception as e:
            # Fail hone wala sawal history se hata do taake chat kharab na ho
            history.pop()
            print(f"\n[API Error] {type(e).__name__}: {e}\n")


if __name__ == "__main__":
    main()