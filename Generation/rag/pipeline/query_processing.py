import json

from langchain_core.messages import HumanMessage

from ..agents.queryDecomposer.graph import graph as query_decomposer_graph
from utils.logger import logger
from .state import PipelineState


def _message_content_as_text(content: object) -> str:
    """Normalize string or block-based LangChain message content."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        text_parts = []
        for block in content:
            if isinstance(block, str):
                text_parts.append(block)
            elif isinstance(block, dict) and isinstance(block.get("text"), str):
                text_parts.append(block["text"])
        return "".join(text_parts)
    return ""


def query_processing(
    state: PipelineState,
) -> dict[str, list[str]]:
    """Decompose the incoming email into queries for document search."""
    incoming_email = state.get("incoming_email")
    if not isinstance(incoming_email, str) or not incoming_email.strip():
        logger.warning("pipeline.query_processing.invalid_input")
        raise ValueError("incoming_email must be a non-empty string")

    normalized_email = incoming_email.strip()
    logger.info(
        "pipeline.query_processing.started",
        incoming_email=normalized_email,
    )

    try:
        result = query_decomposer_graph.invoke(
            {"messages": [HumanMessage(content=normalized_email)]}
        )
    except Exception:
        logger.exception("pipeline.query_processing.decomposition_failed")
        raise

    decomposition = _message_content_as_text(result["messages"][-1].content)
    if not decomposition.strip():
        logger.warning("pipeline.query_processing.empty_decomposition")
        raise TypeError("Query decomposer must return text content")

    try:
        decomposed_queries = json.loads(decomposition)
    except json.JSONDecodeError as error:
        logger.warning(
            "pipeline.query_processing.invalid_json",
            decomposition_characters=len(decomposition),
        )
        raise ValueError("Query decomposer must return a JSON array") from error

    if not isinstance(decomposed_queries, list) or not all(
        isinstance(query, str) for query in decomposed_queries
    ):
        logger.warning("pipeline.query_processing.invalid_query_array")
        raise ValueError("Query decomposer must return an array of strings")

    decomposed_queries = [
        query.strip() for query in decomposed_queries if query.strip()
    ]
    if not decomposed_queries:
        logger.warning("pipeline.query_processing.no_usable_queries")
        raise ValueError("Query decomposer returned no usable queries")

    logger.info(
        "pipeline.query_processing.completed",
        decomposed_queries=decomposed_queries,
    )
    return {"decomposed_queries": decomposed_queries}
