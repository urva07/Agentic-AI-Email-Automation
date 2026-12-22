"""Registry mapping MIME types to document parsers."""

from collections.abc import Mapping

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


def get_parser(
    mime_type: str,
    registry: Mapping[str, type[BaseParser] | BaseParser] | None = None,
) -> BaseParser | None:
    """Resolve a parser instance for a MIME type."""
    normalized_mime_type = mime_type.split(";", 1)[0].strip().lower()
    parser_registry = PARSER_REGISTRY if registry is None else registry
    parser = parser_registry.get(normalized_mime_type)

    if isinstance(parser, type) and issubclass(parser, BaseParser):
        return parser()
    if isinstance(parser, BaseParser):
        return parser
    return None
