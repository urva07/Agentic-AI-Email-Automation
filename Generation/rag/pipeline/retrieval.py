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

    logger.info("pipeline.retrieval.started")
    start = time.perf_counter()
    try:
        retrieved_documents = await retrieve_documents(decomposed_queries)
    except Exception:
        logger.exception(
            "pipeline.retrieval.failed",
            duration_ms=round((time.perf_counter() - start) * 1000, 2),
        )
        raise

    logger.info(
        "pipeline.retrieval.completed",
        duration_ms=round((time.perf_counter() - start) * 1000, 2),
    )
    return {"retrieved_documents": retrieved_documents}
