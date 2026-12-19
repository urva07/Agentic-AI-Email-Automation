"""Google Drive connector configuration schema."""

from typing import Literal

from pydantic import BaseModel

from .base import BaseConnectorConfig


class GoogleDriveSettings(BaseModel):
    folder_id: str
    credentials_secret: str


class GoogleDriveConfig(BaseConnectorConfig):
    type: Literal["google_drive"]
    config: GoogleDriveSettings
