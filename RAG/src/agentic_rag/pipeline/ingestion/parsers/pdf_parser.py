import pymupdf
from datetime import datetime, timezone
from pathlib import Path

from .base_parser import BaseParser


class PDFParser(BaseParser):

    def parse(self, document: dict):

        # Read the raw PDF bytes from the connector.
        pdf_bytes = document["content"]

        # Open the PDF from memory.
        pdf = pymupdf.open(
            stream=pdf_bytes,
            filetype="pdf"
        )

        try:
            # Extract text from every page.
            page_contents = []

            for page_number, page in enumerate(pdf, start=1):

                page_text = page.get_text("text")

                page_contents.append(
                    f"\n--- Page {page_number} ---\n{page_text}"
                )

            extracted_text = "\n".join(page_contents)

            # Extract embedded PDF metadata.
            pdf_metadata = pdf.metadata or {}

            # Get metadata from the connector.
            source_metadata = document["metadata"]

            # Generate a normalized document.
            normalized_document = {
                "source": {
                    "type": "local",
                    "source_id": document["source_id"],
                    "uri": document["file_path"]
                },

                "content": extracted_text,

                "metadata": {
                    "title": (
                        pdf_metadata.get("title")
                        or source_metadata["file_name"]
                    ),

                    "author": pdf_metadata.get("author"),

                    "created_at": self._parse_pdf_date(
                        pdf_metadata.get("creationDate")
                    ),

                    "updated_at": self._parse_pdf_date(
                        pdf_metadata.get("modDate")
                    ),

                    "mime_type": source_metadata["mime_type"],
                    "file_name": source_metadata["file_name"],
                    "file_size": source_metadata["file_size"],
                    "last_modified": source_metadata["last_modified"],
                    "page_count": len(pdf)
                }
            }

            yield normalized_document

        finally:
            pdf.close()

    @staticmethod
    def _parse_pdf_date(value):

        if not value:
            return None

        # PDF dates commonly look like:
        # D:20261215120000

        try:
            value = value.removeprefix("D:")

            parsed_date = datetime.strptime(
                value[:14],
                "%Y%m%d%H%M%S"
            )

            return parsed_date.replace(
                tzinfo=timezone.utc
            ).isoformat()

        except ValueError:
            return None

