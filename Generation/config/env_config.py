"""Load the Generation .env file before categorized secrets are initialized."""

from pathlib import Path

from dotenv import load_dotenv


GENERATION_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


def load_generation_environment() -> None:
    """Load Generation/.env without overriding existing process variables."""
    load_dotenv(GENERATION_ENV_FILE, override=False)


