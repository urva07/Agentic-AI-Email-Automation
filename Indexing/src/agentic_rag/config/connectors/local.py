"""Local filesystem connector configuration schema."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .base import BaseConnectorConfig


class LocalSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    directory: str = Field(min_length=1)


class LocalConfig(BaseConnectorConfig):
    type: Literal["local"]
    config: LocalSettings
