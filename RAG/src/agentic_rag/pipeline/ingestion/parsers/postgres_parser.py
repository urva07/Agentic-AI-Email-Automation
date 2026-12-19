"""Parse PostgreSQL connector documents."""

from collections.abc import Iterator
from typing import Any

from .base_parser import BaseParser


class PostgresParser(BaseParser):
    """Decode PostgreSQL row content as UTF-8 for downstream processing."""

    def parse(self, document: dict[str, Any]) -> Iterator[dict[str, Any]]:
        yield {
            "source": {
                "type": "postgres",
                "source_id": document["source_id"],
                "uri": document["file_path"],
            },
            "content": document["content"].decode("utf-8"),
            "metadata": dict(document["metadata"]),
        }
