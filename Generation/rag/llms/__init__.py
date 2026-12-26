"""Chat model selection for the Generation RAG agents."""

from config import secret_config, settings


def getLLM(agent_name: str):
    """Create the LLM selected in settings for one RAG agent."""
    agent_config = settings.agents.for_name(agent_name)
    provider = agent_config.llm.provider.strip().lower()
    model_config = agent_config.llm.config.to_api_kwargs()

    if provider == "openai":
        from .openAI import getLLM as get_openai_llm

        api_key = secret_config.llm.openai_api_key
        if not api_key:
            raise ValueError("OPENAI_API_KEY is required for the selected agent")
        return get_openai_llm(api_key=api_key, **model_config)
    if provider in {"gemini", "google"}:
        from .gemini import getGeminiLLM

        api_key = secret_config.llm.google_api_key
        if not api_key:
            raise ValueError("GOOGLE_API_KEY or GEMINI_API_KEY is required")
        return getGeminiLLM(api_key=api_key, **model_config)
    raise ValueError(f"Unsupported LLM provider {provider!r} for agent {agent_name!r}")
