"""Common connector configuration model."""

from pydantic import BaseModel, ConfigDict


class BaseConnectorConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: str
    enabled: bool = True
