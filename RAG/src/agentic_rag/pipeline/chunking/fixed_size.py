"""Fixed-size chunking strategy."""

from copy import deepcopy

from .base_chunker import BaseChunker


class FixedSizeChunker(BaseChunker):
    """Chunk documents using a fixed character size."""

    def __init__(self, chunk_size: int = 1000, overlap: int = 0):
        if chunk_size <= 0:
            raise ValueError("chunk_size must be greater than zero")
        if overlap < 0:
            raise ValueError("overlap must be zero or greater")
        if overlap >= chunk_size:
            raise ValueError("overlap must be smaller than chunk_size")

        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk(self, documents: list[dict]) -> list[dict]:
        chunked_documents = []

        for document in documents:
            content = document.get("content", "")
            if not isinstance(content, str) or not content.strip():
                continue

            start = 0
            while start < len(content):
                end = min(start + self.chunk_size, len(content))
                chunk_content = content[start:end].strip()

                if chunk_content:
                    chunk = deepcopy(document)
                    chunk["content"] = chunk_content
                    chunk["document_id"] = self._generate_document_id()
                    chunked_documents.append(chunk)

                if end == len(content):
                    break
                start = end - self.overlap

        return chunked_documents
