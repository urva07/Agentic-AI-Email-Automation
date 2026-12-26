"""Pydantic models for per-agent LLM configuration."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class LLMAPIConfig(BaseModel):
    """Require a model name while allowing provider-specific API options."""

    model_config = ConfigDict(extra="allow", frozen=True, strict=True)
    model: str = Field(min_length=1)

    @field_validator("model")
    @classmethod
    def require_non_whitespace_model(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("model must not be blank")
        return value.strip()

    def to_api_kwargs(self) -> dict[str, object]:
        return self.model_dump(exclude_none=True)


class LLMSettings(BaseModel):
    model_config = ConfigDict(extra="allow", frozen=True)
    provider: str
    config: LLMAPIConfig


class AgentSettings(BaseModel):
    model_config = ConfigDict(extra="allow", frozen=True)
    llm: LLMSettings


class AgentsSettings(BaseModel):
    model_config = ConfigDict(extra="allow", frozen=True)
    query_decomposer: AgentSettings
    mail_generation: AgentSettings

    def for_name(self, name: str) -> AgentSettings:
        try:
            return getattr(self, name)
        except AttributeError as error:
            raise ValueError(f"Unknown configured agent: {name}") from error
