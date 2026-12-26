"""Generation configuration and aggregated environment secrets."""

from dataclasses import dataclass
from pathlib import Path

from .env_config import load_generation_environment

load_generation_environment()

from .non_secrets import load_settings
from .secrets import email_secrets, llm_secrets, retrieval_secrets
from .secrets import EmailSecrets as _EmailSecrets
from .secrets import LLMSecrets as _LLMSecrets
from .secrets import RetrievalSecrets as _RetrievalSecrets


@dataclass(frozen=True, repr=False)
class _SecretConfig:
    """All Generation service secrets grouped by subsystem."""

    llm: _LLMSecrets
    retrieval: _RetrievalSecrets
    email: _EmailSecrets


SETTINGS_FILE = Path(__file__).resolve().parent.parent / "settings.json"
settings = load_settings(SETTINGS_FILE)

secret_config = _SecretConfig(
    llm=llm_secrets,
    retrieval=retrieval_secrets,
    email=email_secrets,
)


__all__ = [
    "settings",
    "secret_config",
]
