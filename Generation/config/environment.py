"""Load and validate Generation's environment settings."""

import os
from pathlib import Path

from dotenv import load_dotenv


GENERATION_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


def load_generation_environment() -> None:
    """Load Generation/.env without overriding existing process variables."""
    load_dotenv(GENERATION_ENV_FILE, override=False)


def positive_int_setting(name: str, default: int) -> int:
    """Read an optional positive integer setting."""
    raw_value = os.getenv(name)
    try:
        value = default if raw_value is None else int(raw_value)
    except ValueError as error:
        raise ValueError(f"{name} must be a positive integer") from error
    if value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return value


def context_max_documents() -> int:
    """Return the maximum number of documents used to build context."""
    return positive_int_setting("RAG_CONTEXT_MAX_DOCUMENTS", 5)
