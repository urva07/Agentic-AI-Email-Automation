"""Pinecone embedding, retrieval, and reranking APIs for generation."""

import asyncio
import os
from functools import lru_cache
from typing import Any, Sequence

from pinecone import AsyncPinecone, Pinecone

from config.environment import load_generation_environment
from utils.logger import logger


load_generation_environment()


class PineconeIntegration:
    """Wrap Pinecone SDK calls used by the generation pipeline."""

    def __init__(
        self,
        api_key: str | None = None,
        index_name: str | None = None,
        embedding_model: str | None = None,
        namespace: str | None = None,
        content_field: str | None = None,
    ) -> None:
        api_key = api_key or os.getenv("PINECONE_API_KEY")
        index_name = index_name or os.getenv("PINECONE_INDEX_NAME")
        if not api_key:
            logger.warning("integrations.pinecone.missing_api_key")
            raise ValueError("PINECONE_API_KEY is required")
        if not index_name:
            logger.warning("integrations.pinecone.missing_index_name")
            raise ValueError("PINECONE_INDEX_NAME is required")

        self.embedding_model = (
            embedding_model
            or os.getenv("PINECONE_EMBEDDING_MODEL")
            or "llama-text-embed-v2"
        )
        self.namespace = (
            namespace
            if namespace is not None
            else os.getenv("PINECONE_NAMESPACE") or "__default__"
        )
        self.content_field = (
            content_field or os.getenv("PINECONE_CONTENT_FIELD") or "chunk_text"
        )
        self.default_top_k = int(os.getenv("PINECONE_TOP_K", "10"))
        if self.default_top_k < 1:
            logger.warning(
                "integrations.pinecone.invalid_default_top_k",
                top_k=self.default_top_k,
            )
            raise ValueError("PINECONE_TOP_K must be greater than zero")

        self.api_key = api_key
        self.client = Pinecone(api_key=api_key)
        self.index = self.client.index(name=index_name)
        logger.info(
            "integrations.pinecone.initialized",
            index_name=index_name,
            embedding_model=self.embedding_model,
            namespace=self.namespace,
        )

    def embed_queries(self, queries: Sequence[str]) -> list[list[float]]:
        """Create dense vectors for query text using Pinecone hosted inference."""
        if not queries:
            logger.debug("integrations.pinecone.embedding_skipped", reason="no_queries")
            return []
        if any(not isinstance(query, str) or not query.strip() for query in queries):
            logger.warning("integrations.pinecone.invalid_embedding_queries")
            raise ValueError("queries must contain only non-empty strings")

        logger.debug(
            "integrations.pinecone.embedding_started",
            queries=list(queries),
            model=self.embedding_model,
        )
        try:
            response = self.client.inference.embed(
                model=self.embedding_model,
                inputs=list(queries),
                parameters={"input_type": "query", "truncate": "END"},
            )
        except Exception:
            logger.exception(
                "integrations.pinecone.embedding_failed",
                queries=list(queries),
                model=self.embedding_model,
            )
            raise
        data = response.get("data") if isinstance(response, dict) else response.data
        embeddings = [
            item.get("values") if isinstance(item, dict) else item.values
            for item in data
        ]
        if len(embeddings) != len(queries):
            logger.error(
                "integrations.pinecone.embedding_count_mismatch",
                queries=list(queries),
            )
            raise ValueError("Pinecone returned an unexpected number of embeddings")
        logger.debug(
            "integrations.pinecone.embedding_completed",
            queries=list(queries),
        )
        return embeddings

    async def retrieve_documents(
        self,
        queries: Sequence[str],
        top_k: int | None = None,
        namespace: str | None = None,
        metadata_filter: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Search document text with Pinecone's integrated embedding field."""
        if not queries:
            logger.debug("integrations.pinecone.retrieval_skipped", reason="no_queries")
            return []
        if any(not isinstance(query, str) or not query.strip() for query in queries):
            logger.warning("integrations.pinecone.invalid_retrieval_queries")
            raise ValueError("queries must contain only non-empty strings")

        unique_queries = list(dict.fromkeys(query.strip() for query in queries))
        result_limit = self.default_top_k if top_k is None else top_k
        if result_limit < 1:
            logger.warning(
                "integrations.pinecone.invalid_top_k",
                top_k=result_limit,
            )
            raise ValueError("top_k must be greater than zero")
        selected_namespace = self.namespace if namespace is None else namespace
        matches_by_id: dict[str, dict[str, Any]] = {}
        include_fields = list(
            dict.fromkeys(
                [
                    self.content_field,
                    "document_id",
                    "source",
                    "path",
                    "uri",
                    "url",
                    "title",
                ]
            )
        )
        async with AsyncPinecone(api_key=self.api_key) as client:
            async with await client.index(host=self.index.host) as index:
                semaphore = asyncio.Semaphore(4)

                async def search_query(query: str) -> Any:
                    query_options: dict[str, Any] = {
                        "score_by": [
                            {
                                "type": "embed",
                                "fields": [self.content_field],
                                "query": query,
                            }
                        ],
                        "top_k": result_limit,
                        "namespace": selected_namespace,
                        "include_fields": include_fields,
                    }
                    if metadata_filter is not None:
                        query_options["filter"] = metadata_filter
                    async with semaphore:
                        return await index.documents.search(**query_options)

                tasks = [
                    asyncio.create_task(search_query(query)) for query in unique_queries
                ]
                try:
                    responses = await asyncio.gather(*tasks)
                finally:
                    for task in tasks:
                        if not task.done():
                            task.cancel()
                    await asyncio.gather(*tasks, return_exceptions=True)

        for response in responses:
            matches = response.matches
            for match in matches:
                record = match.to_dict()
                record_id = match.id
                score = match.score or 0.0
                metadata = {
                    key: value
                    for key, value in record.items()
                    if key not in {"_id", "_score"}
                }
                content = metadata.pop(self.content_field, None)
                if content is not None:
                    metadata["content"] = content
                document = {
                    "id": record_id,
                    "score": score,
                    "metadata": metadata,
                }
                previous = matches_by_id.get(record_id)
                if previous is None or score > previous["score"]:
                    matches_by_id[record_id] = document

        documents = sorted(
            matches_by_id.values(), key=lambda document: document["score"], reverse=True
        )
        return documents

    def rerank_documents(
        self,
        query: str,
        documents: Sequence[dict[str, Any]],
        top_n: int | None = None,
        model: str | None = None,
        rank_field: str = "content",
    ) -> list[dict[str, Any]]:
        """Rerank retrieved documents against one query with Pinecone inference."""
        if not query.strip():
            logger.warning("integrations.pinecone.invalid_rerank_query")
            raise ValueError("query must be a non-empty string")
        if not documents:
            logger.debug("integrations.pinecone.reranking_skipped", reason="no_documents")
            return []

        result_limit = len(documents) if top_n is None else top_n
        if result_limit < 1:
            logger.warning("integrations.pinecone.invalid_top_n", top_n=result_limit)
            raise ValueError("top_n must be greater than zero")
        result_limit = min(result_limit, len(documents))

        rerank_documents = []
        for position, document in enumerate(documents):
            metadata = document.get("metadata") or {}
            text = document.get(rank_field, metadata.get(rank_field))
            if not isinstance(text, str) or not text.strip():
                logger.warning(
                    "integrations.pinecone.document_missing_rank_text",
                    document_position=position,
                    rank_field=rank_field,
                )
                raise ValueError(
                    f"Document at index {position} is missing text field "
                    f"{rank_field!r} for reranking"
                )
            rerank_documents.append({rank_field: text})

        selected_model = (
            model
            or os.getenv("PINECONE_RERANK_MODEL")
            or "bge-reranker-v2-m3"
        )
        response = self.client.inference.rerank(
            model=selected_model,
            query=query,
            documents=rerank_documents,
            top_n=result_limit,
            return_documents=False,
            rank_fields=[rank_field],
        )
        results = (
            response.get("data", [])
            if isinstance(response, dict)
            else response.data
        )

        reranked_documents = []
        for result in results:
            if isinstance(result, dict):
                index = result.get("index")
                score = result.get("score")
            else:
                index = result.index
                score = result.score
            if not isinstance(index, int) or not 0 <= index < len(documents):
                continue

            reranked_document = dict(documents[index])
            reranked_document["rerank_score"] = score
            reranked_documents.append(reranked_document)

        return reranked_documents


@lru_cache(maxsize=1)
def get_pinecone_integration() -> PineconeIntegration:
    """Initialize and cache the Pinecone SDK integration on first use."""
    return PineconeIntegration()


def embed_queries(queries: Sequence[str]) -> list[list[float]]:
    """Module-level API for embedding decomposed queries."""
    return get_pinecone_integration().embed_queries(queries)


async def retrieve_documents(
    queries: Sequence[str],
    top_k: int | None = None,
    namespace: str | None = None,
    metadata_filter: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Module-level API for retrieving and merging document matches."""
    integration = await asyncio.to_thread(get_pinecone_integration)
    return await integration.retrieve_documents(
        queries=queries,
        top_k=top_k,
        namespace=namespace,
        metadata_filter=metadata_filter,
    )


def rerank_documents(
    query: str,
    documents: Sequence[dict[str, Any]],
    top_n: int | None = None,
    model: str | None = None,
    rank_field: str = "content",
) -> list[dict[str, Any]]:
    """Module-level API for reranking retrieved documents."""
    return get_pinecone_integration().rerank_documents(
        query=query,
        documents=documents,
        top_n=top_n,
        model=model,
        rank_field=rank_field,
    )
