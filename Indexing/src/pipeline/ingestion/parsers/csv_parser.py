from .base_parser import BaseParser


class CSVParser(BaseParser):

    def parse(self, document: dict):
        csv_bytes = document["content"]
        extracted_text = csv_bytes.decode("utf-8-sig")

        source_metadata = document["metadata"]

        normalized_document = {
            "source": {
                "type": "local",
                "source_id": document["source_id"],
                "uri": document["file_path"]
            },
            "content": extracted_text,
            "metadata": {
                "title": source_metadata["file_name"],
                "author": None,
                "created_at": None,
                "updated_at": None,
                "mime_type": source_metadata["mime_type"],
                "file_name": source_metadata["file_name"],
                "file_size": source_metadata["file_size"],
                "last_modified": source_metadata["last_modified"]
            }
        }

        yield normalized_document
