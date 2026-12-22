from datetime import datetime, timezone
from io import BytesIO
from zipfile import ZipFile
import xml.etree.ElementTree as ET

from .base_parser import BaseParser


class DOCXParser(BaseParser):

    def parse(self, document: dict):
        docx_bytes = document["content"]

        with ZipFile(BytesIO(docx_bytes)) as docx_file:
            document_xml = docx_file.read("word/document.xml")
            document_root = ET.fromstring(document_xml)

            namespace = {
                "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            }
            paragraph_contents = []

            for paragraph in document_root.findall(".//w:p", namespace):
                paragraph_text = "".join(
                    text.text or ""
                    for text in paragraph.findall(".//w:t", namespace)
                )

                if paragraph_text.strip():
                    paragraph_contents.append(paragraph_text)

            extracted_text = "\n".join(paragraph_contents)
            core_properties = self._read_core_properties(docx_file)

        source_metadata = document["metadata"]

        normalized_document = {
            "source": {
                "type": "local",
                "source_id": document["source_id"],
                "uri": document["file_path"]
            },
            "content": extracted_text,
            "metadata": {
                "title": (
                    core_properties.get("title")
                    or source_metadata["file_name"]
                ),
                "author": core_properties.get("author"),
                "created_at": self._parse_docx_date(
                    core_properties.get("created")
                ),
                "updated_at": self._parse_docx_date(
                    core_properties.get("modified")
                ),
                "mime_type": source_metadata["mime_type"],
                "file_name": source_metadata["file_name"],
                "file_size": source_metadata["file_size"],
                "last_modified": source_metadata["last_modified"]
            }
        }

        yield normalized_document

    @staticmethod
    def _read_core_properties(docx_file):
        properties = {}

        try:
            core_xml = docx_file.read("docProps/core.xml")
        except KeyError:
            return properties

        root = ET.fromstring(core_xml)
        namespaces = {
            "dc": "http://purl.org/dc/elements/1.1/",
            "dcterms": "http://purl.org/dc/terms/",
        }

        title = root.find("dc:title", namespaces)
        author = root.find("dc:creator", namespaces)
        created = root.find("dcterms:created", namespaces)
        modified = root.find("dcterms:modified", namespaces)

        if title is not None:
            properties["title"] = title.text
        if author is not None:
            properties["author"] = author.text
        if created is not None:
            properties["created"] = created.text
        if modified is not None:
            properties["modified"] = modified.text

        return properties

    @staticmethod
    def _parse_docx_date(value):
        if not value:
            return None

        try:
            parsed_date = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )

            if parsed_date.tzinfo is None:
                parsed_date = parsed_date.replace(tzinfo=timezone.utc)

            return parsed_date.isoformat()
        except ValueError:
            return None
