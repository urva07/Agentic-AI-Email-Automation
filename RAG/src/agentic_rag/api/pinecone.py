import os

from pinecone import Pinecone


class PineconeClient:

    def __init__(
        self,
        api_key: str | None = None,
        index_name: str | None = None,
        embedding_model: str | None = None,
    ):
        api_key = api_key or os.getenv("PINECONE_API_KEY")
        index_name = index_name or os.getenv("PINECONE_INDEX_NAME")
        embedding_model = (
            embedding_model
            or os.getenv("PINECONE_EMBEDDING_MODEL")
            or "llama-text-embed-v2"
        )

        if not api_key:
            raise ValueError("PINECONE_API_KEY is required")
        if not index_name:
            raise ValueError("PINECONE_INDEX_NAME is required")

        self.index_name = index_name
        self.embedding_model = embedding_model
        self.client = Pinecone(api_key=api_key)
        self.index = self.client.Index(index_name)

    def embed(self, texts: list[str], input_type: str = "passage"):
        response = self.client.inference.embed(
            model=self.embedding_model,
            inputs=texts,
            parameters={
                "input_type": input_type,
                "truncate": "END",
            },
        )

        embeddings = []
        response_data = (
            response.get("data")
            if isinstance(response, dict)
            else response.data
        )

        for item in response_data:
            values = item.get("values") if isinstance(item, dict) else item.values
            embeddings.append(values)

        return embeddings

    def upsert(self, vectors: list[dict], namespace: str = ""):
        return self.index.upsert(vectors=vectors, namespace=namespace)

    def query(
        self,
        vector: list[float],
        top_k: int = 10,
        namespace: str = "",
        filter: dict | None = None,
        include_metadata: bool = True,
    ):
        return self.index.query(
            vector=vector,
            top_k=top_k,
            namespace=namespace,
            filter=filter,
            include_metadata=include_metadata,
        )
