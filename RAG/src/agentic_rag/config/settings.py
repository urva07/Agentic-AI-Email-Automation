"""Application-level Pydantic settings."""

import os
from typing import Literal

from pydantic import BaseModel, ConfigDict


class ApplicationSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    app_env: str = "development"
    database_url: str | None = None
    redis_url: str | None = None
    vector_db_url: str | None = None
    pinecone_api_key: str | None = None
    pinecone_index_name: str | None = None
    pinecone_embedding_model: str = "llama-text-embed-v2"
    aws_region: str | None = None
    secret_manager: Literal["aws", "vault", "gcp"] | str | None = None
    log_level: str = "INFO"

    @classmethod
    def from_environment(cls) -> "ApplicationSettings":
        return cls.model_validate(
            {
                "app_env": os.getenv("APP_ENV", "development"),
                "database_url": os.getenv("DATABASE_URL"),
                "redis_url": os.getenv("REDIS_URL"),
                "vector_db_url": os.getenv("VECTOR_DB_URL"),
                "pinecone_api_key": os.getenv("PINECONE_API_KEY"),
                "pinecone_index_name": os.getenv("PINECONE_INDEX_NAME"),
                "pinecone_embedding_model": os.getenv(
                    "PINECONE_EMBEDDING_MODEL",
                    "llama-text-embed-v2"
                ),
                "aws_region": os.getenv("AWS_REGION"),
                "secret_manager": os.getenv("SECRET_MANAGER"),
                "log_level": os.getenv("LOG_LEVEL", "INFO").upper(),
            }
        )
