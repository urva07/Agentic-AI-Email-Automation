import os

from pinecone import Pinecone


class PineconeClient:

    def __init__(
        self,
        api_key: str | None = None,
        index_name: str | None = None,
        embedding_model: str | None = None,
        content_field: str | None = None,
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
        self.content_field = (
            content_field
            or os.getenv("PINECONE_CONTENT_FIELD")
            or "chunk_text"
        )
        self.client = Pinecone(api_key=api_key)
        self.index = self.client.index(name=index_name)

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

    def upsert_documents(self, documents: list[dict], namespace: str = "__default__"):
        """Write document records through Pinecone's Documents API."""
        if not documents:
            return None
        return self.index.documents.upsert(
            namespace=namespace,
            documents=documents,
        )

