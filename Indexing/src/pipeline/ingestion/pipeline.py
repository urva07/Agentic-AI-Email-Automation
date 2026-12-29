"""Compose connector retrieval and parser stages."""

from collections.abc import Iterable, Iterator, Mapping
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from config import config
from config.connectors.local import LocalConfig
from pipeline.ingestion.parsers.base_parser import BaseParser
from pipeline.ingestion.parsers.registry import get_parser

from .connectors.base_connector import BaseConnector
from .connectors.local import LocalConnector


def _build_connectors() -> list[BaseConnector]:
    connectors: list[BaseConnector] = []
    for source in config.connectors:
        if not source.enabled:
            continue
        if not isinstance(source, LocalConfig):
            raise ValueError(
                f"Connector is not supported by the ingestion pipeline: {source.type}"
            )
        connectors.append(
            LocalConnector(
                source.config.directory,
                batch_size=config.ingestion.batch_size,
            )
        )
    if not connectors:
        raise ValueError("No connectors are enabled")
    return connectors


class UnsupportedMimeTypeError(ValueError):
    """Raised when a document MIME type has no registered parser."""

    def __init__(self, mime_type: str | None, source_id: Any = None) -> None:
        if mime_type:
            message = f"No parser registered for MIME type: {mime_type}"
        else:
            message = "Document metadata does not contain a MIME type"
        if source_id is not None:
            message = f"{message} (source_id={source_id})"
        super().__init__(message)
        self.mime_type = mime_type
        self.source_id = source_id


class IngestionPipeline:
    """Retrieve source documents and pass parsed batches downstream."""

    def __init__(
        self,
        connectors: Iterable[BaseConnector] | None = None,
        parser_registry: Mapping[
            str,
            type[BaseParser] | BaseParser,
        ] | None = None,
        max_workers: int = 1,
    ) -> None:
        if max_workers < 1:
            raise ValueError("max_workers must be greater than zero")
        self.connectors = tuple(_build_connectors() if connectors is None else connectors)
        self.parser_registry = parser_registry
        self.max_workers = max_workers

    @staticmethod
    def _document_value(document: Any, key: str, default: Any = None) -> Any:
        if isinstance(document, Mapping):
            return document.get(key, default)
        return getattr(document, key, default)

    def _get_parser(self, document: Any) -> BaseParser:
        metadata = self._document_value(document, "metadata", {}) or {}
        value = self._document_value(metadata, "mime_type")
        mime_type = str(value).strip() if value is not None else ""
        parser = get_parser(mime_type, self.parser_registry) if mime_type else None
        if parser is None:
            source_id = self._document_value(document, "source_id")
            raise UnsupportedMimeTypeError(mime_type or None, source_id)
        return parser

    def process_batch(
        self,
        batch: Iterable[Any],
    ) -> Iterator[Any]:
        """Parse one retrieved batch and yield documents one at a time."""
        for document in batch:
            parser = self._get_parser(document)
            parsed_documents = parser.parse(document)
            if isinstance(parsed_documents, Mapping):
                yield parsed_documents
            else:
                yield from parsed_documents

    def _parse_document(self, document: Any) -> list[Any]:
        """Parse one document and collect its outputs for ordered parallel use."""
        parsed_documents = self._get_parser(document).parse(document)
        if isinstance(parsed_documents, Mapping):
            return [parsed_documents]
        return list(parsed_documents)

    def run(
        self,
        checkpoint: Any = None,
    ) -> Iterator[list[Any]]:
        """Yield parsed batches; non-None checkpoints require connector support."""
        if self.max_workers == 1:
            for connector in self.connectors:
                batches = (
                    connector.fetch()
                    if checkpoint is None
                    else connector.fetch(checkpoint=checkpoint)
                )
                for batch in batches:
                    parsed_batch = list(self.process_batch(batch))
                    if parsed_batch:
                        yield parsed_batch
            return

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            for connector in self.connectors:
                batches = (
                    connector.fetch()
                    if checkpoint is None
                    else connector.fetch(checkpoint=checkpoint)
                )
                for batch in batches:
                    parsed_batch = [
                        parsed_document
                        for document_outputs in executor.map(self._parse_document, batch)
                        for parsed_document in document_outputs
                    ]
                    if parsed_batch:
                        yield parsed_batch


def run_ingestion_pipeline(
    connectors: Iterable[BaseConnector] | None = None,
    parser_registry: Mapping[
        str,
        type[BaseParser] | BaseParser,
    ] | None = None,
    checkpoint: Any = None,
    max_workers: int = 1,
) -> Iterator[list[Any]]:
    """Create a pipeline and yield downstream-ready batches."""
    yield from IngestionPipeline(
        connectors,
        parser_registry=parser_registry,
        max_workers=max_workers,
    ).run(checkpoint=checkpoint)
