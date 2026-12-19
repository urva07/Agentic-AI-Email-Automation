import unittest

from src.agentic_rag.pipeline.embedding.pinecone import PineconeEmbedder


class MockPineconeClient:
    def embed(self, texts, input_type="passage"):
        return [[float(index), float(index + 1)] for index, _ in enumerate(texts)]


class PineconeEmbedderTests(unittest.TestCase):
    def test_embeds_chunked_documents(self):
        documents = [
            {"content": "First paragraph.", "document_id": "chunk-first-0"},
            {"content": "Second paragraph.", "document_id": "chunk-second-0"},
        ]

        embedded_documents = PineconeEmbedder(
            client=MockPineconeClient()
        ).embed(documents)

        self.assertIs(embedded_documents, documents)
        self.assertIs(embedded_documents[0], documents[0])
        self.assertIs(embedded_documents[1], documents[1])
        self.assertEqual(documents[0]["embedding"], [0.0, 1.0])
        self.assertEqual(documents[1]["embedding"], [1.0, 2.0])

    def test_returns_empty_array_for_empty_input(self):
        embedded_documents = PineconeEmbedder(
            client=MockPineconeClient()
        ).embed([])

        self.assertEqual(embedded_documents, [])
