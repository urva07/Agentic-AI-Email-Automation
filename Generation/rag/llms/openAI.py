"""OpenAI chat model for use in LangGraph workflows."""

import os

from langchain_openai import ChatOpenAI

from config.environment import load_generation_environment


load_generation_environment()


def getLLM() -> ChatOpenAI:
    """Create the configured OpenAI chat model for Generation workflows."""
    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-6-luna"),
        reasoning_effort="none",
        temperature=0.2,
        service_tier="default",
    )