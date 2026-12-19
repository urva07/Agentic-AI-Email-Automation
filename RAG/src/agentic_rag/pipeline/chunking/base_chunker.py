"""Base interface for chunking strategies."""

from abc import ABC, abstractmethod
import secrets
import threading
import time
from uuid import UUID


_uuid7_lock = threading.Lock()
_last_uuid7_timestamp = 0
_uuid7_sequence = 0


class BaseChunker(ABC):
    """Contract for document chunking implementations."""

    @abstractmethod
    def chunk(self, document):
        """Split a document into chunks."""

    @staticmethod
    def _generate_document_id() -> str:
        global _last_uuid7_timestamp, _uuid7_sequence

        with _uuid7_lock:
            timestamp = time.time_ns() // 1_000_000

            if timestamp == _last_uuid7_timestamp:
                _uuid7_sequence = (_uuid7_sequence + 1) & 0xFFF
                if _uuid7_sequence == 0:
                    timestamp += 1
            else:
                _uuid7_sequence = 0

            _last_uuid7_timestamp = timestamp

            random_b = secrets.randbits(62)
            value = (
                (timestamp << 80)
                | (7 << 76)
                | (_uuid7_sequence << 64)
                | (2 << 62)
                | random_b
            )

        return str(UUID(int=value))
