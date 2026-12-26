"""Google Gemini chat model for LangChain and LangGraph workflows."""

import os

from langchain_google_genai import ChatGoogleGenerativeAI

from config.environment import load_generation_environment


load_generation_environment()


def getGeminiLLM() -> ChatGoogleGenerativeAI:
    """Create a Gemini chat model using the configured Google API key."""
    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Set GOOGLE_API_KEY or GEMINI_API_KEY to use Gemini")

    return ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
        google_api_key=api_key,
        temperature=0.2,
    )
