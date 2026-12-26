from typing import Any
from typing_extensions import TypedDict


class PipelineState(TypedDict, total=False):
    """Data passed between the RAG pipeline stages."""

    incoming_email: str
    decomposed_queries: list[str]
    retrieved_documents: list[dict[str, Any]]
    reranked_documents: list[dict[str, Any]]
    context: str
    generated_mail: dict[str, str]
