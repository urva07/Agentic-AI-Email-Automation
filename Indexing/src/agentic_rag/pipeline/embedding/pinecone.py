from agentic_rag.api.pinecone import PineconeClient


class PineconeEmbedder:
    """Create Pinecone embeddings for chunked documents."""

    def __init__(self, client: PineconeClient | None = None):
        self.client = client or PineconeClient()

    def embed(self, documents: list[dict]) -> list[dict]:
        texts = [document["content"] for document in documents]

        if not texts:
            return []

        vectors = self.client.embed(texts, input_type="passage")

        for document, vector in zip(documents, vectors):
            document["embedding"] = vector

        return documents
