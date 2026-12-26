"""Credentials used by language model providers."""

import os
from dataclasses import dataclass, field


@dataclass(frozen=True, repr=False)
class LLMSecrets:
    openai_api_key: str | None = field(default=None, repr=False)
    google_api_key: str | None = field(default=None, repr=False)

llm_secrets = LLMSecrets(
    openai_api_key=os.getenv("OPENAI_API_KEY"),
    google_api_key=os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY"),
)
