"""Amazon S3 document connector."""

import mimetypes
from collections.abc import Iterator, Mapping
from datetime import datetime, timezone
from typing import Any

import boto3

from agentic_rag.config import config

from .base_connector import BaseConnector


BATCH_SIZE = config.ingestion.batch_size


class S3Connector(BaseConnector):
    """List and download S3 objects in batches."""

    def __init__(
        self,
        bucket: str,
        prefix: str = "",
        region_name: str | None = None,
        credentials: Mapping[str, Any] | None = None,
        client: Any | None = None,
        batch_size: int = BATCH_SIZE,
    ) -> None:
        if not bucket:
            raise ValueError("bucket is required")
        if batch_size <= 0:
            raise ValueError("batch_size must be greater than zero")

        self.bucket = bucket
        self.prefix = prefix
        self.region_name = region_name
        self.credentials = dict(credentials or {})
        self.client = client
        self.batch_size = batch_size

    def _get_client(self) -> Any:
        if self.client is not None:
            return self.client

        client_options: dict[str, Any] = dict(self.credentials)
        if self.region_name:
            client_options["region_name"] = self.region_name
        return boto3.client("s3", **client_options)

    def get_source_id(self, item: Mapping[str, Any]) -> str:
        if "source_id" in item:
            return str(item["source_id"])
        if "Key" in item:
            return str(item["Key"])
        raise KeyError("S3 item does not contain a source_id or Key")

    def _discover_objects(self) -> list[Mapping[str, Any]]:
        client = self._get_client()
        paginator = client.get_paginator("list_objects_v2")
        objects: list[Mapping[str, Any]] = []

        for page in paginator.paginate(Bucket=self.bucket, Prefix=self.prefix):
            objects.extend(
                item
                for item in page.get("Contents", [])
                if not str(item.get("Key", "")).endswith("/")
            )

        return sorted(objects, key=lambda item: str(item.get("Key", "")))

    def fetch(self, checkpoint=None) -> Iterator[list[dict[str, Any]]]:
        client = self._get_client()
        batch: list[dict[str, Any]] = []

        for item in self._discover_objects():
            key = str(item["Key"])
            if checkpoint is not None and key <= str(checkpoint):
                continue

            response = client.get_object(Bucket=self.bucket, Key=key)
            body = response["Body"]
            content = body.read()

            file_name = key.rsplit("/", 1)[-1]
            mime_type = (
                response.get("ContentType")
                or mimetypes.guess_type(file_name)[0]
                or "application/octet-stream"
            )
            last_modified = response.get("LastModified") or item.get("LastModified")
            if isinstance(last_modified, datetime):
                last_modified = last_modified.astimezone(timezone.utc).isoformat()

            document = {
                "source_id": key,
                "file_path": f"s3://{self.bucket}/{key}",
                "content": content,
                "metadata": {
                    "bucket": self.bucket,
                    "key": key,
                    "file_name": file_name,
                    "relative_path": key,
                    "mime_type": mime_type,
                    "file_size": len(content),
                    "last_modified": last_modified,
                    "etag": response.get("ETag") or item.get("ETag"),
                },
            }
            batch.append(document)

            if len(batch) == self.batch_size:
                yield batch
                batch = []

        if batch:
            yield batch
