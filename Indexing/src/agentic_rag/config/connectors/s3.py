"""Amazon S3 connector configuration schema."""

from typing import Literal

from pydantic import BaseModel

from .base import BaseConnectorConfig


class S3Settings(BaseModel):
    bucket: str
    prefix: str = ""
    region_name: str | None = None
    credentials_secret: str | None = None


class S3Config(BaseConnectorConfig):
    type: Literal["s3"]
    config: S3Settings
