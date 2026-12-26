"""OpenAI chat model for use in LangGraph workflows."""

from langchain_openai import ChatOpenAI


def getLLM(api_key: str, **config: object) -> ChatOpenAI:
    """Create an OpenAI model from provider credentials and agent config."""
    return ChatOpenAI(api_key=api_key, **config)
