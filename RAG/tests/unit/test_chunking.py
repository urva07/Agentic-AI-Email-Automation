import unittest
from uuid import UUID

from src.agentic_rag.pipeline.chunking.base_chunker import BaseChunker
from src.agentic_rag.pipeline.chunking.fixed_size import FixedSizeChunker
from src.agentic_rag.pipeline.chunking.recursive import RecursiveChunker
from src.agentic_rag.pipeline.chunking.semantic import SemanticChunker
from src.agentic_rag.pipeline.chunking.sentence import SentenceChunker
from src.agentic_rag.pipeline.chunking.paragraph import ParagraphChunker


class ChunkingScaffoldTests(unittest.TestCase):
    def test_chunkers_remain_abstract(self):
        for chunker in (
            SemanticChunker,
        ):
            with self.subTest(chunker=chunker.__name__):
                self.assertTrue(issubclass(chunker, BaseChunker))
                self.assertEqual(chunker.__abstractmethods__, {"chunk"})
                with self.assertRaises(TypeError):
                    chunker()


class ParagraphChunkerTests(unittest.TestCase):
    def test_chunks_documents_by_paragraph(self):
        documents = [
            {
                "source": {
                    "type": "local",
                    "source_id": "notes.txt",
                    "uri": "/tmp/notes.txt",
                },
                "content": "First paragraph.\n\nSecond paragraph.\n\nThird.",
                "metadata": {"file_name": "notes.txt"},
            }
        ]

        chunks = ParagraphChunker().chunk(documents)

        self.assertEqual(
            [chunk["content"] for chunk in chunks],
            ["First paragraph.", "Second paragraph.", "Third."],
        )
        document_ids = [chunk["document_id"] for chunk in chunks]
        self.assertEqual(len(document_ids), len(set(document_ids)))
        self.assertTrue(
            all(chunk["source"] == documents[0]["source"] for chunk in chunks)
        )

    def test_skips_empty_documents(self):
        documents = [{"source": {"source_id": "empty.txt"}, "content": "  "}]

        self.assertEqual(ParagraphChunker().chunk(documents), [])


class OtherChunkerTests(unittest.TestCase):
    def test_chunk_ids_are_uuid7_and_ordered(self):
        documents = [{"source": {"source_id": "ordered.txt"}, "content": "A. B."}]

        chunks = SentenceChunker(chunk_size=2).chunk(documents)
        ids = [chunk["document_id"] for chunk in chunks]

        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(UUID(identifier).version == 7 for identifier in ids))
        self.assertEqual(ids, sorted(ids))

    def test_fixed_size_chunks_with_overlap(self):
        document = {
            "source": {"source_id": "fixed.txt"},
            "content": "abcdefghij",
        }

        chunks = FixedSizeChunker(
            chunk_size=4,
            overlap=1,
        ).chunk([document])

        self.assertEqual(
            [chunk["content"] for chunk in chunks],
            ["abcd", "defg", "ghij"],
        )

    def test_sentence_chunks_preserve_sentences(self):
        document = {
            "source": {"source_id": "sentences.txt"},
            "content": "First sentence. Second sentence.",
        }

        chunks = SentenceChunker(chunk_size=20).chunk([document])

        self.assertEqual(
            [chunk["content"] for chunk in chunks],
            ["First sentence.", "Second sentence."],
        )

    def test_recursive_chunks_by_paragraph_separator(self):
        document = {
            "source": {"source_id": "recursive.txt"},
            "content": "First paragraph.\n\nSecond paragraph.",
        }

        chunks = RecursiveChunker(
            chunk_size=20,
        ).chunk([document])

        self.assertEqual(
            [chunk["content"] for chunk in chunks],
            ["First paragraph.", "Second paragraph."],
        )