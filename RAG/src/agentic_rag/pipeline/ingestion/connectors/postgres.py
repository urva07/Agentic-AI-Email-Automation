"""PostgreSQL document connector."""

import hashlib
import json
from collections.abc import Iterator, Mapping
from typing import Any

import psycopg

from agentic_rag.config import config
from agentic_rag.pipeline.ingestion.mime_types import POSTGRES_ROW

from .base_connector import BaseConnector


BATCH_SIZE = config.ingestion.batch_size


class PostgresConnector(BaseConnector):
    """Query PostgreSQL rows and yield them as document batches."""

    def __init__(
        self,
        host: str,
        database: str,
        query: str,
        port: int = 5432,
        user: str | None = None,
        password: str | None = None,
        credentials: Mapping[str, Any] | None = None,
        content_column: str = "content",
        connection: Any | None = None,
        batch_size: int = BATCH_SIZE,
    ) -> None:
        if not host:
            raise ValueError("host is required")
        if not database:
            raise ValueError("database is required")
        if not query or not query.strip():
            raise ValueError("query is required")
        if batch_size <= 0:
            raise ValueError("batch_size must be greater than zero")

        credential_values = dict(credentials or {})
        self.host = host
        self.database = database
        self.query = query
        self.port = port
        self.user = user or credential_values.get("user") or credential_values.get("username")
        self.password = password or credential_values.get("password")
        self.content_column = content_column
        self.connection = connection
        self.batch_size = batch_size
        self.owns_connection = connection is None

    def _get_connection(self) -> Any:
        if self.connection is not None:
            return self.connection

        connection_options: dict[str, Any] = {
            "host": self.host,
            "port": self.port,
            "dbname": self.database,
        }
        if self.user:
            connection_options["user"] = self.user
        if self.password:
            connection_options["password"] = self.password

        self.connection = psycopg.connect(**connection_options)
        return self.connection

    def get_source_id(self, item: Mapping[str, Any]) -> str:
        for key in ("source_id", "id", "document_id"):
            if key in item and item[key] is not None:
                return str(item[key])

        serialized = json.dumps(
            dict(item),
            sort_keys=True,
            default=str,
        )
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    @staticmethod
    def _row_to_mapping(row: Any, cursor: Any) -> dict[str, Any]:
        if isinstance(row, Mapping):
            return dict(row)

        description = getattr(cursor, "description", None) or ()
        return {
            str(column[0]): value
            for column, value in zip(description, row)
        }

    @staticmethod
    def _to_bytes(value: Any) -> bytes:
        if isinstance(value, bytes):
            return value
        if isinstance(value, str):
            return value.encode("utf-8")
        if value is None:
            return b""
        return json.dumps(value, sort_keys=True, default=str).encode("utf-8")

    def fetch(self, checkpoint=None) -> Iterator[list[dict[str, Any]]]:
        connection = self._get_connection()
        cursor = connection.cursor()
        batch: list[dict[str, Any]] = []

        try:
            cursor.execute(self.query)

            while True:
                rows = cursor.fetchmany(self.batch_size)
                if not rows:
                    break

                batch = []
                for row in rows:
                    row_mapping = self._row_to_mapping(row, cursor)
                    source_id = self.get_source_id(row_mapping)
                    if checkpoint is not None and source_id <= str(checkpoint):
                        continue

                    content_value = row_mapping.get(
                        self.content_column,
                        row_mapping,
                    )
                    document = {
                        "source_id": source_id,
                        "file_path": (
                            f"postgres://{self.host}:{self.port}/"
                            f"{self.database}/{source_id}"
                        ),
                        "content": self._to_bytes(content_value),
                        "metadata": {
                            "mime_type": POSTGRES_ROW,
                            "host": self.host,
                            "port": self.port,
                            "database": self.database,
                            "query": self.query,
                            "content_column": self.content_column,
                            "row": row_mapping,
                        },
                    }
                    batch.append(document)

                    if len(batch) == self.batch_size:
                        yield batch
                        batch = []

            if batch:
                yield batch
        finally:
            cursor.close()
            if self.owns_connection and self.connection is not None:
                self.connection.close()
