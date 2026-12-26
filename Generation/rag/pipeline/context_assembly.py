from typing import Any

from config.environment import context_max_documents, positive_int_setting
from utils.logger import logger
from .state import PipelineState


def _document_content(document: dict[str, Any], position: int) -> str:
    metadata = document.get("metadata") or {}
    content = document.get("content") or metadata.get("content")
    if not isinstance(content, str) or not content.strip():
        document_id = document.get("id", position)
        raise ValueError(f"Retrieved document {document_id!r} has no text content")
    return content.strip()


def _document_label(document: dict[str, Any], position: int) -> str:
    metadata = document.get("metadata") or {}
    for key in ("title", "source", "url", "document_id"):
        value = metadata.get(key) or document.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return str(document.get("id", position))


def context_assembly(state: PipelineState) -> dict[str, str]:
    """Format top-ranked document chunks into a bounded LLM context."""
    documents = state.get("reranked_documents", [])
    if not documents:
        logger.info(
            "pipeline.context_assembly.skipped",
            reason="no_reranked_documents",
        )
        return {"context": ""}

    logger.info(
        "pipeline.context_assembly.started",
        document_count=len(documents),
    )
    try:
        max_documents = context_max_documents()
        max_chars = positive_int_setting("RAG_CONTEXT_MAX_CHARS", 12000)
        blocks: list[str] = []
        chars_remaining = max_chars

        for position, document in enumerate(documents[:max_documents], start=1):
            content = _document_content(document, position)
            label = _document_label(document, position)
            header = f"[Source {position}: {label}]\n"
            separator = "\n\n" if blocks else ""
            available = chars_remaining - len(separator) - len(header)
            if available <= 0:
                break

            if len(content) > available:
                content = content[: max(0, available - 1)].rstrip() + "…"
            block = f"{separator}{header}{content}"
            blocks.append(block)
            chars_remaining -= len(block)
            if chars_remaining <= 0:
                break
    except Exception:
        logger.exception(
            "pipeline.context_assembly.failed",
            document_count=len(documents),
        )
        raise

    context = "".join(blocks)
    logger.info(
        "pipeline.context_assembly.completed",
        context=context,
    )
    return {"context": context}
