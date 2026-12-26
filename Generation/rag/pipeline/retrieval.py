import time
from typing import Any

from integrations.pinecone import retrieve_documents
from utils.logger import logger
from .state import PipelineState


async def retrieval(state: PipelineState) -> dict[str, list[dict[str, Any]]]:
    """Retrieve and merge documents for each decomposed search query."""
    decomposed_queries = state.get("decomposed_queries", [])
    if not decomposed_queries:
        logger.warning("pipeline.retrieval.missing_decomposed_queries")
        raise ValueError("decomposed_queries must be populated before retrieval")

    query_count = len(decomposed_queries)
    logger.info("pipeline.retrieval.started", query_count=query_count)
    start = time.perf_counter()
    try:
        retrieved_documents = await retrieve_documents(decomposed_queries)
    except Exception:
        logger.exception(
            "pipeline.retrieval.failed",
            query_count=query_count,
            duration_ms=round((time.perf_counter() - start) * 1000, 2),
        )
        raise

    logger.info(
        "pipeline.retrieval.completed",
        query_count=query_count,
        document_count=len(retrieved_documents),
        duration_ms=round((time.perf_counter() - start) * 1000, 2),
        retrieved_documents=retrieved_documents,
    )
    return {"retrieved_documents": retrieved_documents}
