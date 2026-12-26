"""Pydantic application settings loaded from Generation/settings.json."""

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict

from .agents import AgentsSettings
from .rag_pipeline import RAGPipelineSettings
from .service import ServiceSettings


class AppSettings(BaseModel):
    """Typed settings with open higher-level sections."""

    model_config = ConfigDict(extra="allow", frozen=True)

    service: ServiceSettings
    agents: AgentsSettings
    rag_pipeline: RAGPipelineSettings
    email: dict[str, Any] = {}


def load_settings(settings_file: Path) -> AppSettings:
    """Load JSON and validate strict leaf schemas with Pydantic."""
    raw = json.loads(settings_file.read_text(encoding="utf-8"))
    return AppSettings.model_validate(raw)
