"""Application entry point for batch document indexing."""

from collections.abc import Iterator

from config.environment import load_environment
from integrations.pinecone import PineconeClient
from pipeline import (
    IngestionPipeline,
    ParagraphChunker,
    PineconeStorage,
)


def run_pipeline() -> Iterator[list]:
    """Index each parsed batch and yield its storage responses."""
    ingestion = IngestionPipeline()
    client = PineconeClient()
    chunker = ParagraphChunker()
    storage = PineconeStorage(client=client)

    for documents in ingestion.run():
        chunks = chunker.chunk(documents)
        if chunks:
            yield storage.store(chunks)


def main() -> None:
    load_environment()
    while True:
        try:
            input("Press Enter to start the indexing pipeline (Ctrl+C to exit)... ")
        except EOFError:
            print("No interactive input available; exiting.")
            return

        batches = sum(1 for _ in run_pipeline())
        print(f"Indexed {batches} non-empty batches.")


if __name__ == "__main__":
    main()
