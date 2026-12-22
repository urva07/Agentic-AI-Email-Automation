from agentic_rag.api.pinecone import PineconeClient


class PineconeStorage:
    """Store embedded document chunks in a Pinecone index."""

    def __init__(
        self,
        client: PineconeClient | None = None,
        namespace: str = "",
        batch_size: int = 100,
    ):
        if batch_size <= 0:
            raise ValueError("batch_size must be greater than zero")

        self.client = client or PineconeClient()
        self.namespace = namespace
        self.batch_size = batch_size

    def store(self, documents: list[dict]) -> list:
        if not documents:
            return []

        vectors = []

        for index, document in enumerate(documents):
            if "embedding" not in document:
                raise ValueError(
                    f"Document at index {index} does not contain an embedding"
                )
            if "content" not in document:
                raise ValueError(
                    f"Document at index {index} does not contain content"
                )
            if not document.get("document_id"):
                raise ValueError(
                    f"Document at index {index} does not contain a document_id"
                )

            vectors.append(
                {
                    "id": document["document_id"],
                    "values": document["embedding"],
                    "metadata": self._create_metadata(document),
                }
            )

        responses = []
        for start in range(0, len(vectors), self.batch_size):
            batch = vectors[start:start + self.batch_size]
            responses.append(
                self.client.upsert(
                    vectors=batch,
                    namespace=self.namespace,
                )
            )

        return responses

    @staticmethod
    def _create_metadata(document: dict) -> dict:
        metadata = {
            "content": document["content"],
        }

        if document.get("document_id"):
            metadata["document_id"] = document["document_id"]

        source = document.get("source", {})
        for key, value in source.items():
            if value is not None and not isinstance(value, (dict, list)):
                metadata[key] = value

        document_metadata = document.get("metadata", {})
        if isinstance(document_metadata, dict):
            for key, value in document_metadata.items():
                if value is not None and not isinstance(value, (dict, list)):
                    metadata[key] = value

        return metadata
