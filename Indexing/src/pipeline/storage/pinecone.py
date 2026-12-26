import os

from integrations.pinecone import PineconeClient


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
        self.namespace = namespace or os.getenv("PINECONE_NAMESPACE") or "__default__"
        self.content_field = self.client.content_field
        self.batch_size = batch_size

    def store(self, documents: list[dict]) -> list:
        if not documents:
            return []

        documents_to_store = []

        for index, document in enumerate(documents):
            if "content" not in document:
                raise ValueError(
                    f"Document at index {index} does not contain content"
                )
            if not document.get("document_id"):
                raise ValueError(
                    f"Document at index {index} does not contain a document_id"
                )

            stored_document = self._create_document(document, self.content_field)
            stored_document["_id"] = document["document_id"]
            documents_to_store.append(stored_document)

        responses = []
        for start in range(0, len(documents_to_store), self.batch_size):
            batch = documents_to_store[start:start + self.batch_size]
            responses.append(
                self.client.upsert_documents(
                    documents=batch,
                    namespace=self.namespace,
                )
            )

        return responses

    @staticmethod
    def _create_document(document: dict, content_field: str) -> dict:
        stored_document = {content_field: document["content"]}

        if document.get("document_id"):
            stored_document["document_id"] = document["document_id"]

        source = document.get("source", {})
        for key, value in source.items():
            if value is not None and not isinstance(value, (dict, list)):
                stored_document[key] = value

        document_metadata = document.get("metadata", {})
        if isinstance(document_metadata, dict):
            for key, value in document_metadata.items():
                if value is not None and not isinstance(value, (dict, list)):
                    stored_document[key] = value

        return stored_document
