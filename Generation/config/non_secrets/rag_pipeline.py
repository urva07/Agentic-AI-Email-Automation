"""Non-secret retrieval, reranking, and context settings."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class VectorDatabaseConfig:
    index_name: str | None
    namespace: str
    content_field: str
    top_k: int


@dataclass(frozen=True)
class ProviderConfig:
    provider: str
    self_hosted: bool
    config: VectorDatabaseConfig


@dataclass(frozen=True)
class ModelConfig:
    model: str


@dataclass(frozen=True)
class ModelProviderConfig:
    provider: str
    self_hosted: bool
    config: ModelConfig


@dataclass(frozen=True)
class RetrievalSettings:
    vector_database: ProviderConfig
    embedding_model: ModelProviderConfig
    max_concurrent_queries: int


@dataclass(frozen=True)
class RerankingModelConfig:
    model: str
    rank_field: str


@dataclass(frozen=True)
class RerankingModelProviderConfig:
    provider: str
    self_hosted: bool
    config: RerankingModelConfig


@dataclass(frozen=True)
class RerankingSettings:
    model: RerankingModelProviderConfig
    top_n: int


@dataclass(frozen=True)
class ContextAssemblySettings:
    max_documents: int
    max_characters: int


@dataclass(frozen=True)
class RAGPipelineSettings:
    retrieval: RetrievalSettings
    reranking: RerankingSettings
    context_assembly: ContextAssemblySettings


def load_rag_pipeline_settings(raw: dict[str, Any]) -> RAGPipelineSettings:
    """Build typed retrieval, reranking, and context settings."""
    retrieval = raw["retrieval"]
    vector = retrieval["vector_database"]
    embedding = retrieval["embedding_model"]
    reranking = raw["reranking"]
    reranking_model = reranking["model"]

    return RAGPipelineSettings(
        retrieval=RetrievalSettings(
            vector_database=ProviderConfig(
                provider=vector["provider"],
                self_hosted=vector["self_hosted"],
                config=VectorDatabaseConfig(**vector["config"]),
            ),
            embedding_model=ModelProviderConfig(
                provider=embedding["provider"],
                self_hosted=embedding["self_hosted"],
                config=ModelConfig(**embedding["config"]),
            ),
            max_concurrent_queries=retrieval["max_concurrent_queries"],
        ),
        reranking=RerankingSettings(
            model=RerankingModelProviderConfig(
                provider=reranking_model["provider"],
                self_hosted=reranking_model["self_hosted"],
                config=RerankingModelConfig(**reranking_model["config"]),
            ),
            top_n=reranking["top_n"],
        ),
        context_assembly=ContextAssemblySettings(**raw["context_assembly"]),
    )
