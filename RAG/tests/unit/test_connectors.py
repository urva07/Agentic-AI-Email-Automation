import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from agentic_rag.pipeline.ingestion.connectors.base_connector import BaseConnector
from agentic_rag.pipeline.ingestion.connectors.google_drive import GoogleDriveConnector
from agentic_rag.pipeline.ingestion.connectors.local import LocalConnector
from agentic_rag.pipeline.ingestion.connectors.postgres import PostgresConnector
from agentic_rag.pipeline.ingestion.connectors.s3 import S3Connector
from agentic_rag.pipeline.ingestion.connectors.slack import SlackConnector
from agentic_rag.pipeline.ingestion.connectors.website import WebsiteConnector


class ConnectorScaffoldTests(unittest.TestCase):
    def test_connectors_remain_abstract(self):
        for connector in (
            SlackConnector,
            WebsiteConnector,
        ):
            with self.subTest(connector=connector.__name__):
                self.assertTrue(issubclass(connector, BaseConnector))
                self.assertEqual(
                    connector.__abstractmethods__, {"fetch", "get_source_id"}
                )
                with self.assertRaises(TypeError):
                    connector()


class LocalConnectorTests(unittest.TestCase):
    def test_yields_files_in_batches(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "a.txt").write_text("A", encoding="utf-8")
            (root / "nested").mkdir()
            (root / "nested" / "b.pdf").write_bytes(b"PDF")

            batches = list(LocalConnector(root).fetch(batch_size=1))

            self.assertEqual(len(batches), 2)
            self.assertTrue(all(len(batch) == 1 for batch in batches))
            self.assertEqual(
                {document["metadata"]["file_name"] for batch in batches for document in batch},
                {"a.txt", "b.pdf"},
            )

    def test_constructor_batch_size_and_fetch_override(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "a.txt").write_text("A", encoding="utf-8")
            (root / "b.txt").write_text("B", encoding="utf-8")
            connector = LocalConnector(root, batch_size=1)

            self.assertEqual([len(batch) for batch in connector.fetch()], [1, 1])
            self.assertEqual([len(batch) for batch in connector.fetch(batch_size=2)], [2])


class S3ConnectorTests(unittest.TestCase):
    def test_yields_objects_in_batches(self):
        body = MagicMock()
        body.read.return_value = b"S3 content"

        paginator = MagicMock()
        paginator.paginate.return_value = [
            {
                "Contents": [
                    {"Key": "docs/a.txt", "ETag": "a"},
                    {"Key": "docs/b.pdf", "ETag": "b"},
                ]
            }
        ]

        client = MagicMock()
        client.get_paginator.return_value = paginator
        client.get_object.return_value = {
            "Body": body,
            "ContentType": "text/plain",
            "ETag": "etag",
        }

        batches = list(
            S3Connector(
                bucket="documents",
                prefix="docs/",
                client=client,
                batch_size=1,
            ).fetch()
        )

        self.assertEqual(len(batches), 2)
        self.assertEqual(batches[0][0]["content"], b"S3 content")
        self.assertEqual(batches[0][0]["metadata"]["bucket"], "documents")


class GoogleDriveConnectorTests(unittest.TestCase):
    def test_yields_drive_files_in_batches(self):
        list_request = MagicMock()
        list_request.execute.return_value = {
            "files": [
                {
                    "id": "file-1",
                    "name": "guide.txt",
                    "mimeType": "text/plain",
                    "size": "7",
                }
            ]
        }

        files_resource = MagicMock()
        files_resource.list.return_value = list_request

        get_request = MagicMock()
        get_request.execute.return_value = b"content"
        files_resource.get_media.return_value = get_request

        service = MagicMock()
        service.files.return_value = files_resource

        batches = list(
            GoogleDriveConnector(
                folder_id="folder-1",
                service=service,
                batch_size=1,
            ).fetch()
        )

        self.assertEqual(len(batches), 1)
        self.assertEqual(batches[0][0]["source_id"], "file-1")
        self.assertEqual(batches[0][0]["content"], b"content")


class PostgresConnectorTests(unittest.TestCase):
    def test_yields_query_rows_in_batches(self):
        cursor = MagicMock()
        cursor.description = [
            ("id",),
            ("content",),
        ]
        cursor.fetchmany.side_effect = [
            [(1, "First"), (2, "Second")],
            [],
        ]

        connection = MagicMock()
        connection.cursor.return_value = cursor

        batches = list(
            PostgresConnector(
                host="localhost",
                database="rag",
                query="SELECT id, content FROM documents",
                connection=connection,
                batch_size=2,
            ).fetch()
        )

        cursor.execute.assert_called_once_with(
            "SELECT id, content FROM documents"
        )
        self.assertEqual(len(batches), 1)
        self.assertEqual(batches[0][0]["source_id"], "1")
        self.assertEqual(batches[0][0]["content"], b"First")
