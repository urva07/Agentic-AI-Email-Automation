"""Pydantic schemas for retrieval, reranking, and context leaf configs."""

from pydantic import BaseModel, ConfigDict, Field


class StrictLeaf(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class OpenSection(BaseModel):
    model_config = ConfigDict(extra="allow", frozen=True)


class VectorDatabaseConfig(StrictLeaf):
    index_name: str | None
    namespace: str
    content_field: str
    top_k: int = Field(gt=0)


class ProviderConfig(OpenSection):
    provider: str
    self_hosted: bool
    config: VectorDatabaseConfig


class ModelConfig(StrictLeaf):
    model: str = Field(min_length=1)


class ModelProviderConfig(OpenSection):
    provider: str
    self_hosted: bool
    config: ModelConfig


class RetrievalSettings(OpenSection):
    vector_database: ProviderConfig
    embedding_model: ModelProviderConfig
    max_concurrent_queries: int = Field(gt=0)


class RerankingModelConfig(StrictLeaf):
    model: str = Field(min_length=1)
    rank_field: str = Field(min_length=1)


class RerankingModelProviderConfig(OpenSection):
    provider: str
    self_hosted: bool
    config: RerankingModelConfig


class RerankingSettings(OpenSection):
    model: RerankingModelProviderConfig
    top_n: int = Field(gt=0)


class ContextAssemblySettings(StrictLeaf):
    max_documents: int = Field(gt=0)
    max_characters: int = Field(gt=0)


class RAGPipelineSettings(OpenSection):
    retrieval: RetrievalSettings
    reranking: RerankingSettings
    context_assembly: ContextAssemblySettings
