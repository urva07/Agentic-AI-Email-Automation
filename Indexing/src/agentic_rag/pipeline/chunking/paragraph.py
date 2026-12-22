import re
from copy import deepcopy

from .base_chunker import BaseChunker


class ParagraphChunker(BaseChunker):
    """Chunk documents by paragraph boundaries."""

    def chunk(self, documents: list[dict]) -> list[dict]:
        chunked_documents = []

        for document in documents:
            content = document.get("content", "")
            if not isinstance(content, str):
                continue

            paragraphs = [
                paragraph.strip()
                for paragraph in re.split(r"\n\s*\n+", content)
                if paragraph.strip()
            ]

            for paragraph in paragraphs:
                chunk = deepcopy(document)
                chunk["content"] = paragraph
                chunk["document_id"] = self._generate_document_id()
                chunked_documents.append(chunk)

        return chunked_documents