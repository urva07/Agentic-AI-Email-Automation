"""External service clients used by the generation pipeline."""

from typing import TYPE_CHECKING

from .pinecone import (
    PineconeIntegration,
    embed_queries,
    get_pinecone_integration,
    rerank_documents,
    retrieve_documents,
)

if TYPE_CHECKING:
    if __package__ == "integrations":
        from email_senders.gmail import GmailIntegration, send_email as send_gmail
    else:
        from ..email_senders.gmail import GmailIntegration, send_email as send_gmail


def __getattr__(name: str) -> object:
    if name in {"GmailIntegration", "send_gmail"}:
        if __package__ == "integrations":
            from email_senders.gmail import GmailIntegration, send_email
        else:
            from ..email_senders.gmail import GmailIntegration, send_email
        return GmailIntegration if name == "GmailIntegration" else send_email
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "GmailIntegration",
    "PineconeIntegration",
    "embed_queries",
    "get_pinecone_integration",
    "rerank_documents",
    "retrieve_documents",
    "send_gmail",
]