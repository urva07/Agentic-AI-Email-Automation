"""Google Gemini chat model for LangChain and LangGraph workflows."""

from langchain_google_genai import ChatGoogleGenerativeAI


def getGeminiLLM(api_key: str, **config: object) -> ChatGoogleGenerativeAI:
    """Create a Gemini model from provider credentials and agent config."""
    return ChatGoogleGenerativeAI(
        google_api_key=api_key,
        **config,
    )
