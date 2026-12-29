# Agentic RAG

A Python project layout for building an agentic retrieval-augmented generation
application. The structure keeps document ingestion, retrieval, answer
generation, agent orchestration, and evaluation as separate components.

## Project layout

```text
RAG/
├── data/
├── docs/
├── src/
│   ├── agents/
│   ├── api/
│   ├── app.py
│   ├── config/
│   ├── memory/
│   ├── observability/
│   ├── pipeline/
│   │   ├── chunking/
│   │   ├── ingestion/
│   │   ├── retrieval/
│   │   ├── generation/
│   │   └── evaluation/
│   └── tools/
└── tests/
    ├── integration/
    └── unit/
```

## Component responsibilities

- `agents/`: orchestration, agent state, and routing between tools.
- `api/`: application entry points and HTTP interface.
- `config/`: ingestion YAML defaults, environment loading, and connector settings.
- `pipeline/ingestion/`: document loading, chunking, and indexing workflows.
  Its `connectors/`, `parsers/`, and `schemas/` packages are scaffolds for
  source integrations, document formats, and document models.
- `pipeline/chunking/`: chunking strategy scaffolds for fixed-size, recursive,
  sentence-based, and semantic chunking.
- `pipeline/retrieval/`: embeddings, vector-store access, retrieval, and reranking.
- `pipeline/generation/`: model interface and grounded response construction.
- `memory/`: conversation and session memory.
- `tools/`: capabilities exposed to agents, such as document search.
- `pipeline/evaluation/`: evaluation datasets and retrieval/answer quality metrics.
- `observability/`: tracing, logging, and instrumentation.
- `data/`: local input and derived data; keep private or generated files out of
  version control.
- `tests/`: unit and integration tests.

Import the implemented ingestion, chunking, embedding, and storage components
through top-level packages such as `pipeline`.

## Ingestion pipeline

`IngestionPipeline.run()` yields parsed batches from its connectors. By
default, ingestion creates enabled connectors from the configuration; callers
can also supply connector instances explicitly. Parser selection uses each
document's `metadata["mime_type"]`; missing or unsupported MIME types raise an
error. A non-`None` checkpoint requires every supplied connector to support the
`checkpoint` argument.
PostgreSQL documents use the custom MIME type
`application/vnd.agentic-rag.postgres-row`; their content must be UTF-8.

The application entry point processes each ingestion batch through paragraph
chunking and upserts the resulting documents through Pinecone's Documents API
before fetching the next batch. The index must have an embedding-enabled string
field matching `PINECONE_CONTENT_FIELD` (default `chunk_text`). Paragraphs are
separated by blank lines; the configured chunk size and overlap do not apply to
this strategy. Empty batches of chunks are skipped.

The local connector reads all files under its configured directory. Supported
formats include PDF, DOCX, CSV, and JSON. Files without a registered MIME type,
including the checked-in `data/.gitkeep` placeholder and `.txt` files,
cause an error. Remove the placeholder locally before running the pipeline.
Pinecone embeds the content field using the model configured in the index schema.
Each run generates new chunk IDs, so rerunning it adds documents rather than
replacing previously indexed chunks.

## Configuration

Edit `src/config/connectors/config.yaml` to select the source and
set the ingestion batch size. The bundled configuration enables the local
connector at `data`, relative to the working directory. Other bundled
connector entries are disabled examples; configuration-based ingestion
currently supports only local connectors and raises an error if another type
is enabled.

```python
from config import load_config, load_environment

load_environment()  # Reads .env from the current working directory, if present.
config = load_config()  # Or load_config("my-config.yaml").
print(config.ingestion.batch_size)
```

`load_environment` leaves existing process environment variables unchanged.
Set `PINECONE_API_KEY` and `PINECONE_INDEX_NAME` in the environment or a
local `.env` file. Set `PINECONE_CONTENT_FIELD` to the embedding-enabled string
field in the document index, or keep its default `chunk_text`. The embedding model
is configured in the Pinecone index schema. Keep credentials out of YAML and
version control.

## Setup

Requires Python 3.11 or newer.

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
cd Indexing
pip install -e ".[dev]"
```

Alternatively, install only runtime dependencies with
`pip install -r requirements.text`. Without an editable installation, run the
application with `PYTHONPATH=src python -m app`. Keep the dependency versions
in `requirements.text` aligned with `pyproject.toml`.

Copy `.env.example` to `.env`, configure Pinecone, and place supported documents
in `data`. Remove `data/.gitkeep` locally, then run:

```bash
python -m app
```
