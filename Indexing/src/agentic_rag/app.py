"""Application entry point for batch document indexing."""

from collections.abc import Iterator

from agentic_rag.api.pinecone import PineconeClient
from agentic_rag.pipeline import (
    IngestionPipeline,
    ParagraphChunker,
    PineconeEmbedder,
    PineconeStorage,
)


def run_pipeline() -> Iterator[list]:
    """Index each parsed batch and yield its storage responses."""
    ingestion = IngestionPipeline()
    client = PineconeClient()
    chunker = ParagraphChunker()
    embedder = PineconeEmbedder(client=client)
    storage = PineconeStorage(client=client)

    for documents in ingestion.run():
        chunks = chunker.chunk(documents)
        if chunks:
            yield storage.store(embedder.embed(chunks))


def main() -> None:
    batches = sum(1 for _ in run_pipeline())
    print(f"Indexed {batches} non-empty batches.")


if __name__ == "__main__":
    main()