# Agentic RAG

A Python project layout for building an agentic retrieval-augmented generation
application. The structure keeps document ingestion, retrieval, answer
generation, agent orchestration, and evaluation as separate components.

## Project layout

```text
RAG/
├── data/
│   ├── processed/
│   └── raw/
├── docs/
├── src/
│   └── agentic_rag/
│       ├── agents/
│       ├── api/
│       ├── evaluation/
│       ├── generation/
│       ├── ingestion/
│       ├── memory/
│       ├── observability/
│       ├── retrieval/
│       └── tools/
└── tests/
    ├── integration/
    └── unit/
```

## Component responsibilities

- `agents/`: orchestration, agent state, and routing between tools.
- `api/`: application entry points and HTTP interface.
- `ingestion/`: document loading, chunking, and indexing workflows.
- `retrieval/`: embeddings, vector-store access, retrieval, and reranking.
- `generation/`: model interface and grounded response construction.
- `memory/`: conversation and session memory.
- `tools/`: capabilities exposed to agents, such as document search.
- `evaluation/`: evaluation datasets and retrieval/answer quality metrics.
- `observability/`: tracing, logging, and instrumentation.
- `data/`: local input and derived data; keep private or generated files out of
  version control.
- `tests/`: unit and integration tests.

The modules are intentionally empty scaffolds. Choose model providers,
frameworks, vector stores, and persistence implementations to fit the project.

## Setup

Requires Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Copy `.env.example` to `.env` and set values when adding integrations that need
configuration.
