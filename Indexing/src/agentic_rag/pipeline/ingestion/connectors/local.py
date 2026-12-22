from .base_connector import BaseConnector
import mimetypes
from pathlib import Path
from agentic_rag.config import config


BATCH_SIZE = config.ingestion.batch_size

class LocalConnector(BaseConnector):

    def __init__(self, directory, batch_size=BATCH_SIZE):
        self.directory = Path(directory).resolve()
        self.batch_size = batch_size

        if not self.directory.is_dir():
            raise NotADirectoryError(self.directory)

    def get_source_id(self, item):
        return item["relative_path"]

    def _discover_files(self):
        """Discover all files without reading their contents."""

        files = [
            path
            for path in self.directory.rglob("*")
            if path.is_file() and not path.is_symlink()
        ]

        return sorted(files)

    def _read_file(self, file_path):
        """Read a file and attach its metadata."""

        content = file_path.read_bytes()

        mime_type, _ = mimetypes.guess_type(file_path.name)

        return {
            "source_id": self.get_source_id({
                "relative_path": str(
                    file_path.relative_to(self.directory)
                )
            }),
            "file_path": str(file_path),
            "content": content,
            "metadata": {
                "file_name": file_path.name,
                "relative_path": str(
                    file_path.relative_to(self.directory)
                ),
                "mime_type": mime_type or "application/octet-stream",
                "file_size": len(content),
                "last_modified": file_path.stat().st_mtime
            }
        }

    def fetch(self, batch_size=None):

        if batch_size is None:
            batch_size = self.batch_size

        if batch_size <= 0:
            raise ValueError("batch_size must be greater than zero")

        # First discover all available files.
        files = self._discover_files()

        # Read and yield one batch at a time.
        for start in range(0, len(files), batch_size):

            file_batch = files[start:start + batch_size]

            extracted_batch = []

            for file_path in file_batch:
                try:
                    document = self._read_file(file_path)
                    extracted_batch.append(document)

                except OSError as error:
                    print(f"Failed to read {file_path}: {error}")

            if extracted_batch:
                yield extracted_batch