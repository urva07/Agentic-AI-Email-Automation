"""Non-secret HTTP service settings."""

from pydantic import BaseModel, ConfigDict, Field


class ServiceSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    host: str = Field(min_length=1)
    port: int = Field(gt=0, le=65535)
