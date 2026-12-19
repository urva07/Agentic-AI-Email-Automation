"""Connector configuration schemas and loading."""

from .loader import load_config
from .settings import IngestionConfig

__all__ = ["IngestionConfig", "load_config"]
