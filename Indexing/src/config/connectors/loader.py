"""Load and validate connector and ingestion configuration."""

from pathlib import Path

import yaml

from .settings import IngestionConfig


def load_config(path: str | Path | None = None) -> IngestionConfig:
    """Load and validate YAML ingestion configuration."""
    config_path = (
        Path(path)
        if path is not None
        else Path(__file__).with_name("config.yaml")
    )

    try:
        with config_path.open(encoding="utf-8") as config_file:
            raw_config = yaml.safe_load(config_file)
    except FileNotFoundError as error:
        raise FileNotFoundError(f"Configuration file not found: {config_path}") from error
    except yaml.YAMLError as error:
        raise ValueError(f"Invalid YAML in configuration file: {config_path}") from error

    if not isinstance(raw_config, dict):
        raise ValueError("Configuration root must be a mapping")

    return IngestionConfig.model_validate(raw_config)
