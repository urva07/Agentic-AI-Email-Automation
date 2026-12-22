"""Application environment-variable loading."""

from pathlib import Path

from dotenv import load_dotenv

from .settings import ApplicationSettings


def load_environment(path: str | Path = ".env") -> bool:
    """Load a dotenv file without overriding existing process variables."""
    return load_dotenv(dotenv_path=path, override=False)


def load_application_settings() -> ApplicationSettings:
    """Load application settings from process environment variables."""
    return ApplicationSettings.from_environment()
