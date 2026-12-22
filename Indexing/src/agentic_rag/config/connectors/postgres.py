"""PostgreSQL connector configuration schema."""

from typing import Literal

from pydantic import BaseModel

from .base import BaseConnectorConfig


class PostgreSQLSettings(BaseModel):
    host: str
    database: str
    port: int = 5432
    user: str | None = None
    query: str | None = None
    content_column: str = "content"
    credentials_secret: str


class PostgreSQLConfig(BaseConnectorConfig):
    type: Literal["postgres"]
    config: PostgreSQLSettings
