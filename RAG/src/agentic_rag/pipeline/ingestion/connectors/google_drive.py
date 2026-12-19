"""Google Drive document connector."""

import mimetypes
from collections.abc import Iterator, Mapping
from typing import Any

from google.auth import default
from google.oauth2 import service_account
from googleapiclient.discovery import build

from agentic_rag.config import config

from .base_connector import BaseConnector


BATCH_SIZE = config.ingestion.batch_size


class GoogleDriveConnector(BaseConnector):
    """List and download Google Drive files in batches."""

    def __init__(
        self,
        folder_id: str,
        credentials: Any | None = None,
        service: Any | None = None,
        batch_size: int = BATCH_SIZE,
    ) -> None:
        if not folder_id:
            raise ValueError("folder_id is required")
        if batch_size <= 0:
            raise ValueError("batch_size must be greater than zero")

        self.folder_id = folder_id
        self.credentials = credentials
        self.service = service
        self.batch_size = batch_size

    def _get_service(self) -> Any:
        if self.service is not None:
            return self.service

        scopes = ["https://www.googleapis.com/auth/drive.readonly"]
        credentials = self.credentials

        if isinstance(credentials, Mapping):
            credentials_info = dict(credentials)
            service_account_file = credentials_info.pop("service_account_file", None)
            if service_account_file:
                resolved_credentials = service_account.Credentials.from_service_account_file(
                    service_account_file,
                    scopes=scopes,
                )
            elif credentials_info.get("type") == "service_account":
                resolved_credentials = service_account.Credentials.from_service_account_info(
                    credentials_info,
                    scopes=scopes,
                )
            else:
                raise ValueError(
                    "Google Drive credentials must be an authorized Credentials object "
                    "or service-account data"
                )
        elif credentials is not None:
            resolved_credentials = credentials
        else:
            resolved_credentials, _ = default(scopes=scopes)

        return build("drive", "v3", credentials=resolved_credentials)

    def get_source_id(self, item: Mapping[str, Any]) -> str:
        if "source_id" in item:
            return str(item["source_id"])
        if "id" in item:
            return str(item["id"])
        raise KeyError("Google Drive item does not contain a source_id or id")

    def _discover_files(self) -> list[Mapping[str, Any]]:
        service = self._get_service()
        files: list[Mapping[str, Any]] = []
        page_token: str | None = None

        while True:
            response = (
                service.files()
                .list(
                    q=f"'{self.folder_id}' in parents and trashed=false",
                    fields=(
                        "nextPageToken,files(id,name,mimeType,size,"
                        "modifiedTime,createdTime,webViewLink)"
                    ),
                    pageToken=page_token,
                )
                .execute()
            )
            files.extend(
                item
                for item in response.get("files", [])
                if item.get("mimeType") != "application/vnd.google-apps.folder"
            )
            page_token = response.get("nextPageToken")
            if not page_token:
                break

        return sorted(
            files,
            key=lambda item: (
                str(item.get("name", "")),
                str(item.get("id", "")),
            ),
        )

    def _read_file(self, item: Mapping[str, Any]) -> dict[str, Any]:
        service = self._get_service()
        file_id = str(item["id"])
        name = str(item.get("name", file_id))
        mime_type = str(
            item.get("mimeType")
            or mimetypes.guess_type(name)[0]
            or "application/octet-stream"
        )

        if mime_type.startswith("application/vnd.google-apps."):
            content = (
                service.files()
                .export_media(fileId=file_id, mimeType="text/plain")
                .execute()
            )
            mime_type = "text/plain"
        else:
            content = service.files().get_media(fileId=file_id).execute()

        if isinstance(content, str):
            content = content.encode("utf-8")
        elif not isinstance(content, bytes):
            content = bytes(content)

        return {
            "source_id": file_id,
            "file_path": item.get("webViewLink") or f"google_drive://{file_id}",
            "content": content,
            "metadata": {
                "folder_id": self.folder_id,
                "file_id": file_id,
                "file_name": name,
                "relative_path": name,
                "mime_type": mime_type,
                "file_size": len(content),
                "last_modified": item.get("modifiedTime"),
                "created_at": item.get("createdTime"),
                "web_url": item.get("webViewLink"),
            },
        }

    def fetch(self, checkpoint=None) -> Iterator[list[dict[str, Any]]]:
        batch: list[dict[str, Any]] = []

        for item in self._discover_files():
            source_id = self.get_source_id(item)
            if checkpoint is not None and source_id <= str(checkpoint):
                continue

            batch.append(self._read_file(item))
            if len(batch) == self.batch_size:
                yield batch
                batch = []

        if batch:
            yield batch
