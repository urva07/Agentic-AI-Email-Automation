import unittest

from src.agentic_rag.pipeline.storage.pinecone import PineconeStorage


class MockPineconeClient:
    def __init__(self):
        self.calls = []

    def upsert(self, vectors, namespace=""):
        self.calls.append({
            "vectors": vectors,
            "namespace": namespace,
        })
        return {"upserted": len(vectors)}


class PineconeStorageTests(unittest.TestCase):
    def test_stores_embedded_documents_as_pinecone_vectors(self):
        client = MockPineconeClient()
        documents = [
            {
                "document_id": "chunk-first-0",
                "source": {
                    "type": "local",
                    "source_id": "first.txt",
                    "uri": "/tmp/first.txt",
                },
                "content": "First paragraph.",
                "metadata": {
                    "file_name": "first.txt",
                    "mime_type": "text/plain",
                },
                "embedding": [0.1, 0.2],
            },
            {
                "document_id": "chunk-first-1",
                "source": {
                    "type": "local",
                    "source_id": "first.txt",
                    "uri": "/tmp/first.txt",
                },
                "content": "Second paragraph.",
                "metadata": {
                    "file_name": "first.txt",
                    "mime_type": "text/plain",
                },
                "embedding": [0.3, 0.4],
            },
        ]

        responses = PineconeStorage(
            client=client,
            namespace="documents",
        ).store(documents)

        self.assertEqual(responses, [{"upserted": 2}])
        self.assertEqual(client.calls[0]["namespace"], "documents")
        self.assertEqual(
            [vector["id"] for vector in client.calls[0]["vectors"]],
            ["chunk-first-0", "chunk-first-1"],
        )
        self.assertEqual(
            client.calls[0]["vectors"][0]["values"],
            [0.1, 0.2],
        )
        self.assertEqual(
            client.calls[0]["vectors"][0]["metadata"]["content"],
            "First paragraph.",
        )

    def test_empty_documents_do_not_upsert(self):
        client = MockPineconeClient()

        responses = PineconeStorage(client=client).store([])

        self.assertEqual(responses, [])
        self.assertEqual(client.calls, [])

    def test_missing_embedding_is_reported(self):
        client = MockPineconeClient()

        with self.assertRaisesRegex(ValueError, "does not contain an embedding"):
            PineconeStorage(client=client).store([{"content": "Text"}])
