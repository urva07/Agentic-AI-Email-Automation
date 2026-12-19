"""Central configuration entry point for the RAG application."""

from .connectors.loader import load_config
from .connectors.settings import IngestionConfig
from .environment import load_application_settings, load_environment
from .settings import ApplicationSettings

load_environment()

config = load_config()
application_settings = load_application_settings()

__all__ = [
    "ApplicationSettings",
    "IngestionConfig",
    "application_settings",
    "config",
    "load_application_settings",
    "load_config",
    "load_environment",
]
