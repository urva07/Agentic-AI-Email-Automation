import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from agentic_rag import app
from agentic_rag.config.connectors.settings import IngestionConfig
from agentic_rag.pipeline.ingestion import pipeline as ingestion_pipeline
from agentic_rag.pipeline.ingestion.pipeline import UnsupportedMimeTypeError


def local_config(directory):
    return IngestionConfig.model_validate(
        {
            "ingestion": {"batch_size": 1},
            "connectors": [
                {"type": "local", "config": {"directory": str(directory)}},
            ],
        }
    )


class AppTests(unittest.TestCase):
    def test_indexes_paragraphs_one_configured_batch_at_a_time(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "a.csv").write_text(
                "First paragraph.\n\nSecond paragraph.", encoding="utf-8"
            )
            (root / "b.csv").write_text("", encoding="utf-8")
            (root / "c.csv").write_text("Third paragraph.", encoding="utf-8")
            client = MagicMock()
            client.embed.side_effect = lambda texts, input_type: [
                [float(index)] for index, _ in enumerate(texts)
            ]
            client.upsert.side_effect = lambda vectors, namespace: {
                "count": len(vectors)
            }

            with (
                patch.object(ingestion_pipeline, "config", local_config(root)),
                patch.object(app, "PineconeClient", return_value=client),
            ):
                batches = app.run_pipeline()
                self.assertEqual(next(batches), [{"count": 2}])
                self.assertEqual(client.embed.call_count, 1)
                self.assertEqual(
                    client.embed.call_args.args[0],
                    ["First paragraph.", "Second paragraph."],
                )
                self.assertEqual(
                    [
                        vector["metadata"]["content"]
                        for vector in client.upsert.call_args.kwargs["vectors"]
                    ],
                    ["First paragraph.", "Second paragraph."],
                )

                self.assertEqual(next(batches), [{"count": 1}])
                self.assertEqual(client.embed.call_count, 2)
                self.assertEqual(client.embed.call_args.args[0], ["Third paragraph."])
                with self.assertRaises(StopIteration):
                    next(batches)

    def test_unsupported_mime_type_propagates(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "unsupported.txt").write_text("text", encoding="utf-8")
            with (
                patch.object(ingestion_pipeline, "config", local_config(root)),
                patch.object(app, "PineconeClient") as client,
            ):
                with self.assertRaises(UnsupportedMimeTypeError):
                    list(app.run_pipeline())
                client.return_value.upsert.assert_not_called()

    def test_storage_errors_propagate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "document.csv").write_text("content", encoding="utf-8")
            client = MagicMock()
            client.embed.return_value = [[1.0]]
            client.upsert.side_effect = RuntimeError("storage failure")
            with (
                patch.object(ingestion_pipeline, "config", local_config(root)),
                patch.object(app, "PineconeClient", return_value=client),
            ):
                with self.assertRaisesRegex(RuntimeError, "storage failure"):
                    list(app.run_pipeline())

