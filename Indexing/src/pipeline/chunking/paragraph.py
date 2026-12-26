import re
from copy import deepcopy

from .base_chunker import BaseChunker


class ParagraphChunker(BaseChunker):
    """Chunk documents by paragraph boundaries."""

    @staticmethod
    def _is_heading(line: str) -> bool:
        words = line.split()
        if not words or len(line) > 60 or len(words) > 5:
            return False
        if line.endswith((".", "!", "?", ":", ";", ",")):
            return False
        return words[0][0].isupper()

    @classmethod
    def _split_paragraphs(cls, content: str) -> list[str]:
        paragraphs = []
        for block in re.split(r"\n\s*\n+", content):
            lines = [line.strip() for line in block.splitlines() if line.strip()]
            current = []
            for line in lines:
                if re.fullmatch(r"--- Page \d+ ---", line):
                    continue
                if current and cls._is_heading(line):
                    paragraphs.append(" ".join(current))
                    current = []
                current.append(line)
            if current:
                paragraphs.append(" ".join(current))
        return paragraphs

    def chunk(self, documents: list[dict]) -> list[dict]:
        chunked_documents = []

        for document in documents:
            content = document.get("content", "")
            if not isinstance(content, str):
                continue

            paragraphs = self._split_paragraphs(content)

            for paragraph in paragraphs:
                chunk = deepcopy(document)
                chunk["content"] = paragraph
                chunk["document_id"] = self._generate_document_id()
                chunked_documents.append(chunk)

        return chunked_documents
