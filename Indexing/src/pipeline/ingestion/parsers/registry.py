"""Registry mapping MIME types to document parsers."""

from collections.abc import Mapping
from functools import lru_cache

from ..mime_types import POSTGRES_ROW
from .base_parser import BaseParser
from .csv_parser import CSVParser
from .docx_parser import DOCXParser
from .json_parser import JSONParser
from .pdf_parser import PDFParser
from .postgres_parser import PostgresParser


PARSER_REGISTRY: dict[str, type[BaseParser]] = {
    POSTGRES_ROW: PostgresParser,
    "application/pdf": PDFParser,
    "application/x-pdf": PDFParser,
    "application/json": JSONParser,
    "text/json": JSONParser,
    "text/csv": CSVParser,
    "application/csv": CSVParser,
    "application/vnd.ms-excel": CSVParser,
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": DOCXParser,
}


def _instantiate_parser(parser: type[BaseParser] | BaseParser) -> BaseParser | None:
    if isinstance(parser, type) and issubclass(parser, BaseParser):
        return parser()
    if isinstance(parser, BaseParser):
        return parser
    return None


@lru_cache(maxsize=None)
def _get_default_parser(normalized_mime_type: str) -> BaseParser | None:
    parser = PARSER_REGISTRY.get(normalized_mime_type)
    return _instantiate_parser(parser) if parser is not None else None


def get_parser(
    mime_type: str,
    registry: Mapping[str, type[BaseParser] | BaseParser] | None = None,
) -> BaseParser | None:
    """Resolve a parser instance for a MIME type.

    Parser instances from the built-in registry are cached by normalized MIME
    type. Custom registries are resolved on each call to avoid retaining parser
    instances beyond the registry's own lifecycle.
    """
    normalized_mime_type = mime_type.split(";", 1)[0].strip().lower()
    if registry is None:
        return _get_default_parser(normalized_mime_type)

    parser = registry.get(normalized_mime_type)
    return _instantiate_parser(parser) if parser is not None else None
