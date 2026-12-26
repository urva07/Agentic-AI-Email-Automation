"""Non-secret agent and LLM provider settings."""

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class LLMAPIConfig:
    model: str
    reasoning_effort: str | None = None
    temperature: float | None = None

    def to_api_kwargs(self) -> dict[str, Any]:
        """Return configured values suitable for the selected LLM client."""
        return {key: value for key, value in asdict(self).items() if value is not None}


@dataclass(frozen=True)
class AgentSettings:
    llm: str
    config: LLMAPIConfig


@dataclass(frozen=True)
class AgentsSettings:
    query_decomposer: AgentSettings
    mail_generation: AgentSettings

    def for_name(self, name: str) -> AgentSettings:
        try:
            return getattr(self, name)
        except AttributeError as error:
            raise ValueError(f"Unknown configured agent: {name}") from error


def load_agent_settings(raw: dict[str, Any]) -> AgentsSettings:
    """Build typed settings for the configured RAG agents."""
    def load_agent(name: str) -> AgentSettings:
        agent = raw[name]
        return AgentSettings(
            llm=agent["llm"],
            config=LLMAPIConfig(**agent["config"]),
        )

    return AgentsSettings(
        query_decomposer=load_agent("query_decomposer"),
        mail_generation=load_agent("mail_generation"),
    )
