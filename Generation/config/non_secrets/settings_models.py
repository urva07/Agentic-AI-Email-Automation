"""Aggregate typed non-secret settings loaded from the JSON configuration."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .agents import AgentsSettings, load_agent_settings
from .email import EmailSettings, load_email_settings
from .rag_pipeline import RAGPipelineSettings, load_rag_pipeline_settings
from .service import ServiceSettings


@dataclass(frozen=True)
class AppSettings:
    service: ServiceSettings
    agents: AgentsSettings
    rag_pipeline: RAGPipelineSettings
    email: EmailSettings


def load_settings(settings_file: Path) -> AppSettings:
    """Load JSON settings and construct the typed application settings tree."""
    raw: dict[str, Any] = json.loads(settings_file.read_text(encoding="utf-8"))
    return AppSettings(
        service=ServiceSettings(**raw["service"]),
        agents=load_agent_settings(raw["agents"]),
        rag_pipeline=load_rag_pipeline_settings(raw["rag_pipeline"]),
        email=load_email_settings(raw["email"]),
    )
