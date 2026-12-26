"""Chat model selection for the Generation RAG agents."""

import os

from config.environment import load_generation_environment


def getLLM():
    """Create the chat model selected by ``LLM_PROVIDER``."""
    load_generation_environment()
    provider = os.getenv("LLM_PROVIDER", "openai").strip().lower()

    if provider == "openai":
        from .openAI import getLLM as get_openai_llm

        return get_openai_llm()
    if provider in {"gemini", "google"}:
        from .gemini import getGeminiLLM

        return getGeminiLLM()
    raise ValueError("LLM_PROVIDER must be 'openai' or 'gemini'")
