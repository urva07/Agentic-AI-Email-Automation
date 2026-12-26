"""External service clients used by the generation pipeline."""

if __package__ == "integrations":
    from email_senders.gmail import GmailIntegration, send_email as send_gmail
else:
    from ..email_senders.gmail import GmailIntegration, send_email as send_gmail

from .pinecone import (
    PineconeIntegration,
    embed_queries,
    get_pinecone_integration,
    rerank_documents,
    retrieve_documents,
)

__all__ = [
    "GmailIntegration",
    "PineconeIntegration",
    "embed_queries",
    "get_pinecone_integration",
    "rerank_documents",
    "retrieve_documents",
    "send_gmail",
]