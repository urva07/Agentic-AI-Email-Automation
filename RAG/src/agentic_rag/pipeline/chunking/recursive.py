"""Recursive chunking strategy."""

from copy import deepcopy

from .base_chunker import BaseChunker


class RecursiveChunker(BaseChunker):
    """Chunk documents recursively by preferred delimiters."""

    def __init__(
        self,
        chunk_size: int = 1000,
        overlap: int = 0,
        separators: list[str] | None = None,
    ):
        if chunk_size <= 0:
            raise ValueError("chunk_size must be greater than zero")
        if overlap < 0:
            raise ValueError("overlap must be zero or greater")
        if overlap >= chunk_size:
            raise ValueError("overlap must be smaller than chunk_size")

        self.chunk_size = chunk_size
        self.overlap = overlap
        self.separators = separators or ["\n\n", "\n", ". ", " ", ""]

    def chunk(self, documents: list[dict]) -> list[dict]:
        chunked_documents = []

        for document in documents:
            content = document.get("content", "")
            if not isinstance(content, str) or not content.strip():
                continue

            parts = self._split_text(content, self.separators)

            for part in parts:
                chunk = deepcopy(document)
                chunk["content"] = part
                chunk["document_id"] = self._generate_document_id()
                chunked_documents.append(chunk)

        return chunked_documents

    def _split_text(self, text: str, separators: list[str]) -> list[str]:
        if len(text) <= self.chunk_size:
            stripped = text.strip()
            return [stripped] if stripped else []

        separator = next(
            (
                candidate
                for candidate in separators
                if candidate and candidate in text
            ),
            "",
        )

        if separator:
            separator_index = separators.index(separator)
            remaining_separators = separators[separator_index + 1:]
            pieces = text.split(separator)
        else:
            remaining_separators = []
            pieces = [
                text[index:index + self.chunk_size]
                for index in range(0, len(text), self.chunk_size)
            ]

        output = []
        current = ""

        for piece in pieces:
            piece = piece.strip()
            if not piece:
                continue

            candidate = (
                f"{current}{separator}{piece}"
                if current and separator
                else piece
            )

            if len(candidate) <= self.chunk_size:
                current = candidate
                continue

            if current:
                output.append(current)

            if len(piece) > self.chunk_size:
                if remaining_separators:
                    output.extend(
                        self._split_text(piece, remaining_separators)
                    )
                else:
                    output.extend(
                        [
                            piece[index:index + self.chunk_size]
                            for index in range(
                                0,
                                len(piece),
                                self.chunk_size,
                            )
                        ]
                    )
                current = ""
            else:
                current = piece

        if current:
            output.append(current)

        return self._apply_overlap(output)

    def _apply_overlap(self, parts: list[str]) -> list[str]:
        if self.overlap <= 0 or len(parts) <= 1:
            return parts

        overlapped = []
        previous = ""

        for part in parts:
            if previous:
                overlap_text = previous[-self.overlap:].strip()
                candidate = f"{overlap_text} {part}".strip()
                if len(candidate) <= self.chunk_size:
                    part = candidate
            overlapped.append(part)
            previous = part

        return overlapped
