from typing import Any

from config.environment import context_max_documents
from integrations.pinecone import rerank_documents
from utils.logger import logger
from .state import PipelineState


def reranking(state: PipelineState) -> dict[str, list[dict[str, Any]]]:
    """Rerank retrieved documents against the incoming email."""
    documents = state.get("retrieved_documents", [])
    if not documents:
        logger.info("pipeline.reranking.skipped", reason="no_retrieved_documents")
        return {"reranked_documents": []}

    incoming_email = state.get("incoming_email")
    if not isinstance(incoming_email, str) or not incoming_email.strip():
        logger.warning(
            "pipeline.reranking.invalid_input",
            document_count=len(documents),
        )
        raise ValueError("incoming_email must be a non-empty string for reranking")

    query = incoming_email.strip()
    logger.info(
        "pipeline.reranking.started",
        query=query,
        document_count=len(documents),
    )
    try:
        reranked_documents = rerank_documents(
            query=query,
            documents=documents,
            top_n=context_max_documents(),
        )
    except Exception:
        logger.exception(
            "pipeline.reranking.failed",
            query=query,
            document_count=len(documents),
        )
        raise

    logger.info(
        "pipeline.reranking.completed",
        query=query,
        reranked_documents=reranked_documents,
    )
    return {"reranked_documents": reranked_documents}
