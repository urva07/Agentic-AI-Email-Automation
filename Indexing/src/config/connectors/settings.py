"""Pydantic configuration models."""

from typing import Annotated, Union

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .google_drive import GoogleDriveConfig
from .local import LocalConfig
from .postgres import PostgreSQLConfig
from .s3 import S3Config
from .website import WebsiteConfig


class ChunkingConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chunk_size: int = Field(default=1000, ge=1)
    chunk_overlap: int = Field(default=150, ge=0)

    @model_validator(mode="after")
    def validate_overlap(self) -> "ChunkingConfig":
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        return self


class IngestionSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    batch_size: int = Field(default=100, ge=1)
    retry_attempts: int = Field(default=3, ge=0)
    chunking: ChunkingConfig = Field(default_factory=ChunkingConfig)


ConnectorConfig = Annotated[
    Union[GoogleDriveConfig, LocalConfig, S3Config, WebsiteConfig, PostgreSQLConfig],
    Field(discriminator="type"),
]


class IngestionConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ingestion: IngestionSettings = Field(default_factory=IngestionSettings)
    connectors: list[ConnectorConfig] = Field(default_factory=list)
