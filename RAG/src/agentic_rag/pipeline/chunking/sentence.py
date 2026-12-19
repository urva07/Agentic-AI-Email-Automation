"""Sentence-based chunking strategy."""

import re
from copy import deepcopy

from .base_chunker import BaseChunker


class SentenceChunker(BaseChunker):
    """Chunk documents while preserving sentence boundaries."""

    def __init__(self, chunk_size: int = 1000):
        if chunk_size <= 0:
            raise ValueError("chunk_size must be greater than zero")
        self.chunk_size = chunk_size

    def chunk(self, documents: list[dict]) -> list[dict]:
        chunked_documents = []

        for document in documents:
            content = document.get("content", "")
            if not isinstance(content, str) or not content.strip():
                continue

            sentences = [
                sentence.strip()
                for sentence in re.split(
                    r"(?<=[.!?])(?:\s+|\n+)",
                    content,
                )
                if sentence.strip()
            ]

            parts = self._group_sentences(sentences)

            for part in parts:
                chunk = deepcopy(document)
                chunk["content"] = part
                chunk["document_id"] = self._generate_document_id()
                chunked_documents.append(chunk)

        return chunked_documents

    def _group_sentences(self, sentences: list[str]) -> list[str]:
        groups = []
        current = ""

        for sentence in sentences:
            candidate = f"{current} {sentence}".strip()

            if current and len(candidate) > self.chunk_size:
                groups.append(current)
                current = sentence
            else:
                current = candidate

            if len(current) > self.chunk_size:
                for start in range(0, len(current), self.chunk_size):
                    group = current[start:start + self.chunk_size].strip()
                    if group:
                        groups.append(group)
                current = ""

        if current:
            groups.append(current)

        return groups
