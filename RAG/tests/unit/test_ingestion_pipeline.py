import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from agentic_rag.config.connectors.settings import IngestionConfig
from agentic_rag.pipeline.ingestion import pipeline as ingestion_pipeline
from agentic_rag.pipeline.ingestion.connectors.local import LocalConnector
from agentic_rag.pipeline.ingestion.connectors.postgres import PostgresConnector
from agentic_rag.pipeline.ingestion.parsers.base_parser import BaseParser
from agentic_rag.pipeline.ingestion.pipeline import (
    IngestionPipeline,
    UnsupportedMimeTypeError,
    run_ingestion_pipeline,
)


class MockConnector:
    def __init__(self, batches):
        self.batches = batches
        self.checkpoints = []

    def fetch(self, checkpoint=None):
        self.checkpoints.append(checkpoint)
        yield from self.batches


class PassthroughParser(BaseParser):
    def parse(self, document):
        yield {
            "source": {
                "source_id": document["source_id"],
                "uri": document["file_path"],
            },
            "content": document["content"].decode("utf-8"),
            "metadata": document["metadata"],
        }


class FailingParser(BaseParser):
    def parse(self, document):
        yield {"content": "partial"}
        raise TypeError("parser failure")


class InvalidParser(BaseParser):
    def parse(self, document):
        return None


class IngestionPipelineTests(unittest.TestCase):
    def test_selects_enabled_configured_connectors_and_batch_size(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "a.csv").write_text("first", encoding="utf-8")
            (root / "b.csv").write_text("second", encoding="utf-8")
            config = IngestionConfig.model_validate(
                {
                    "ingestion": {"batch_size": 1},
                    "connectors": [
                        {
                            "type": "website",
                            "enabled": False,
                            "config": {"urls": ["https://example.com"]},
                        },
                        {"type": "local", "config": {"directory": str(root)}},
                    ],
                }
            )

            with patch.object(ingestion_pipeline, "config", config):
                batches = list(run_ingestion_pipeline())

            self.assertEqual(
                [[document["content"] for document in batch] for batch in batches],
                [["first"], ["second"]],
            )

    def test_rejects_missing_or_unsupported_configured_connectors(self):
        configurations = [
            ({"connectors": []}, "No connectors are enabled"),
            (
                {
                    "connectors": [
                        {
                            "type": "website",
                            "config": {"urls": ["https://example.com"]},
                        }
                    ]
                },
                "Connector is not supported by the ingestion pipeline: website",
            ),
        ]
        for raw_config, message in configurations:
            with self.subTest(message=message):
                config = IngestionConfig.model_validate(raw_config)
                with patch.object(ingestion_pipeline, "config", config):
                    with self.assertRaisesRegex(ValueError, message):
                        list(run_ingestion_pipeline())

    def test_explicit_connectors_do_not_use_configuration(self):
        config = IngestionConfig.model_validate({"connectors": []})
        with patch.object(ingestion_pipeline, "config", config):
            self.assertEqual(list(run_ingestion_pipeline([])), [])

    def test_postgres_documents_are_parsed_in_batches(self):
        cursor = MagicMock()
        cursor.description = [("id",), ("content",)]
        cursor.fetchmany.side_effect = [
            [(1, "hello"), (2, {"label": "world"})],
            [(3, "")],
            [],
        ]
        connection = MagicMock()
        connection.cursor.return_value = cursor
        connector = PostgresConnector(
            host="localhost",
            database="rag",
            query="SELECT id, content FROM documents",
            connection=connection,
            batch_size=2,
        )

        batches = list(IngestionPipeline([connector]).run())

        self.assertEqual([len(batch) for batch in batches], [2, 1])
        first, second = batches[0]
        self.assertEqual(first["source"]["type"], "postgres")
        self.assertEqual(first["source"]["source_id"], "1")
        self.assertEqual(first["source"]["uri"], "postgres://localhost:5432/rag/1")
        self.assertEqual(first["content"], "hello")
        self.assertEqual(second["content"], '{"label": "world"}')
        self.assertEqual(first["metadata"]["database"], "rag")
        self.assertEqual(
            first["metadata"]["mime_type"], "application/vnd.agentic-rag.postgres-row"
        )
        self.assertEqual(batches[1][0]["content"], "")

    def test_postgres_invalid_utf8_fails_explicitly(self):
        cursor = MagicMock()
        cursor.description = [("id",), ("content",)]
        cursor.fetchmany.side_effect = [[(1, b"\xff")], []]
        connection = MagicMock()
        connection.cursor.return_value = cursor
        connector = PostgresConnector(
            host="localhost",
            database="rag",
            query="SELECT id, content FROM documents",
            connection=connection,
        )

        with self.assertRaises(UnicodeDecodeError):
            list(IngestionPipeline([connector]).run())

    def test_local_connector_yields_parsed_document(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "document.csv"
            path.write_text("column\nvalue\n", encoding="utf-8")

            batches = list(IngestionPipeline([LocalConnector(directory)]).run())

            self.assertEqual(len(batches), 1)
            self.assertEqual(batches[0][0]["content"], "column\nvalue\n")
            self.assertEqual(batches[0][0]["source"]["source_id"], "document.csv")

    def test_parser_type_error_is_not_swallowed(self):
        document = {
            "source_id": "broken",
            "metadata": {"mime_type": "text/plain"},
        }
        pipeline = IngestionPipeline(
            [MockConnector([[document]])],
            parser_registry={"text/plain": FailingParser()},
        )

        with self.assertRaisesRegex(TypeError, "parser failure"):
            list(pipeline.run())

    def test_parser_returning_none_fails_explicitly(self):
        document = {"source_id": "broken", "metadata": {"mime_type": "text/plain"}}
        pipeline = IngestionPipeline(
            [MockConnector([[document]])],
            parser_registry={"text/plain": InvalidParser()},
        )

        with self.assertRaises(TypeError):
            list(pipeline.run())

    def test_registry_selects_parser_by_mime_not_filename(self):
        document = {
            "source_id": "misleading.pdf",
            "file_path": "/data/misleading.pdf",
            "content": b'{"value": 1}',
            "metadata": {
                "mime_type": "Application/JSON; charset=utf-8",
                "file_name": "misleading.pdf",
                "file_size": 12,
                "last_modified": 0,
            },
        }

        batches = list(IngestionPipeline([MockConnector([[document]])]).run())

        self.assertIn('"value": 1', batches[0][0]["content"])

    def test_run_yields_parsed_batches_and_passes_checkpoint(self):
        connector = MockConnector(
            [
                [
                    {
                        "source_id": "a.txt",
                        "file_path": "/data/a.txt",
                        "content": b"first",
                        "metadata": {"mime_type": "text/plain"},
                    }
                ],
                [
                    {
                        "source_id": "b.txt",
                        "file_path": "/data/b.txt",
                        "content": b"second",
                        "metadata": {"mime_type": "text/plain"},
                    }
                ],
            ]
        )
        pipeline = IngestionPipeline(
            [connector],
            parser_registry={"text/plain": PassthroughParser()},
        )

        batches = list(pipeline.run(checkpoint="a.txt"))

        self.assertEqual(len(batches), 2)
        self.assertEqual(batches[0][0]["content"], "first")
        self.assertEqual(connector.checkpoints, ["a.txt"])

    def test_standalone_generator_raises_for_unregistered_mimetype(self):
        connector = MockConnector(
            [
                [
                    {
                        "source_id": "unknown.bin",
                        "file_path": "/data/unknown.bin",
                        "content": b"\x00\x01",
                        "metadata": {"mime_type": "application/octet-stream"},
                    }
                ]
            ]
        )

        with self.assertRaises(UnsupportedMimeTypeError):
            list(run_ingestion_pipeline([connector]))

    def test_missing_mimetype_raises_error(self):
        connector = MockConnector(
            [
                [
                    {
                        "source_id": "unknown.bin",
                        "file_path": "/data/unknown.bin",
                        "content": b"\x00\x01",
                        "metadata": {},
                    }
                ]
            ]
        )

        with self.assertRaisesRegex(
            UnsupportedMimeTypeError,
            "does not contain a MIME type",
        ):
            list(run_ingestion_pipeline([connector]))
