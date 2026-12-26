# Agentic RAG Email Automation

An end-to-end retrieval-augmented generation project for producing email reply
drafts grounded in an organization's documents. The repository separates
document indexing from request-time generation: the Indexing application parses
and stores source documents in Pinecone, and the Generation API retrieves
relevant chunks and uses LLM agents to draft a structured reply.

## How it works

```mermaid
flowchart LR
    Sources[Document sources] --> Connectors[Connectors and parsers]
    Connectors --> Batches[Parsed document batches]
    Batches --> Chunk[Paragraph chunking]
    Chunk --> Store[Pinecone vector index]
    Email[Inbound email webhook] --> Guard[Input checks]
    Guard --> Decompose[Query decomposer agent]
    Decompose --> Retrieve[Concurrent Pinecone retrieval]
    Store --> Retrieve
    Retrieve --> Rerank[Pinecone reranking]
    Rerank --> Context[Context assembly]
    Context --> Draft[Mail generation agent]
    Draft --> Reply[Structured email draft JSON]
```

### Indexing

`Indexing/` contains a generator-based ingestion pipeline. Enabled connectors
fetch source documents in batches; the pipeline selects a parser using each
document's MIME type and yields parsed batches downstream. The application
chunks each batch by paragraph and upserts the chunks to Pinecone before
requesting the next batch, which limits memory use for larger collections.

Connector modules cover local files, Amazon S3, Google Drive, PostgreSQL, and
websites. The default YAML configuration enables the local connector. The
current configuration-driven `IngestionPipeline` runner only builds local
connectors; enabling another connector type there raises an error. Parser
implementations cover PDF, DOCX, CSV, JSON, and PostgreSQL rows. Unsupported or
missing MIME types raise an error.

Chunking strategies include paragraph, fixed-size, recursive, sentence, and
semantic chunkers. The application entry point currently uses paragraph
chunking. Pinecone storage expects an embedding-enabled string field matching
the configured content field, `chunk_text` by default. Re-running ingestion
creates new chunk IDs, so it adds records instead of replacing earlier chunks.

### Generation

`Generation/` contains a FastAPI webhook and a LangGraph RAG pipeline. The
`POST /webhook` endpoint accepts an inbound email payload with Postmark-style
fields such as `From`, `To`, `Subject`, and `TextBody` or `HtmlBody`. It turns the
message into pipeline input and returns a draft with `subject` and `body` fields.
The webhook does not send the reply.

The graph applies input checks, decomposes the email into search queries,
retrieves matching Pinecone documents concurrently, reranks them, assembles a
bounded context, and generates and validates a structured reply. The query
decomposer and mail generation agents each have their own LLM provider and
parameters.

## Repository layout

```text
.
├── Indexing/
│   ├── data/                  # Local source documents
│   ├── docs/                  # Indexing architecture notes
│   ├── src/
│   │   ├── config/            # Ingestion and connector configuration
│   │   ├── pipeline/          # Connectors, parsers, chunking, storage
│   │   ├── integrations/      # Pinecone client
│   │   └── app.py             # Indexing entry point
│   └── tests/
├── Generation/
│   ├── config/
│   │   ├── secrets/           # Secret categories loaded from .env
│   │   └── non_secrets/       # Typed settings models
│   ├── rag/                   # Agents and LangGraph pipeline stages
│   ├── integrations/          # Pinecone retrieval and reranking
│   ├── email_senders/         # Gmail and Postmark sender integrations
│   ├── settings.json          # Non-secret Generation settings
│   ├── requirements.txt
│   └── server.py              # API server entry point
└── README.md
```

## Requirements and setup

Python 3.11 or newer is required. The two applications have separate dependency
definitions. From the repository root, create and activate a virtual
environment, then install both:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e "./Indexing[dev]"
python -m pip install -r Generation/requirements.txt
```

The root `.gitignore` excludes `.venv/`, `.env`, Python bytecode, and common
test/tool caches. Do not commit API keys, passwords, or other credentials.

## Configure and run Indexing

1. Copy `Indexing/.env.example` to `Indexing/.env` and set the Pinecone API key
   and index name.
2. Review `Indexing/src/config/connectors/config.yaml`. The default enables the
   `local` connector and reads from `Indexing/data` when run from that directory.
3. Place supported files in `Indexing/data` and run:

   ```bash
   cd Indexing
   python -m app
   ```

The ingestion configuration includes a batch size and connector entries. The
Pinecone index must have an embedding-enabled string field that matches
`PINECONE_CONTENT_FIELD` (default `chunk_text`). Check the Indexing
[README](Indexing/README.md) and [architecture notes](Indexing/docs/architecture.md)
for connector and pipeline details.

## Configure and run Generation

Generation reads non-secret configuration from `Generation/settings.json`.
This file contains server settings, per-agent LLM choices, Pinecone retrieval
and reranking configuration, context limits, and email provider settings. The
JSON is validated by Pydantic models in `Generation/config/non_secrets/`. Leaf
configs with fixed schemas reject unknown fields; agent LLM configs require a
non-empty `model` but allow additional provider API options. Higher-level
sections and email settings remain extensible.

Copy the example and fill in credentials for the providers you use:

```dotenv
cp Generation/.env.example Generation/.env
```

Gemini can use `GOOGLE_API_KEY` or `GEMINI_API_KEY`. Gmail sending uses
`GMAIL_APP_PASSWORD`; Postmark sending uses `POSTMARK_SERVER_TOKEN`. Keep actual
credentials in `.env` or a secret manager, never in `settings.json`.

Configure the Pinecone index name and model choices in `Generation/settings.json`,
then start the API from the repository root:

```bash
python Generation/server.py
```

The configured local server listens on `http://127.0.0.1:8000`. Send a request
with `curl`:

```bash
curl -X POST http://127.0.0.1:8000/webhook \
  -H 'Content-Type: application/json' \
  -d '{"From":"customer@example.com","To":"support@example.com","Subject":"Question","TextBody":"Could you explain the leave policy?"}'
```

The response is JSON containing the generated `subject` and `body`. The
Generation README has additional details about the API, email providers, and
deployment.

## Configuration and credentials

The Indexing and Generation applications use separate configuration paths:

| Area | Non-secret settings | Secrets |
| --- | --- | --- |
| Indexing | `Indexing/src/config/connectors/config.yaml` | `Indexing/.env` |
| Generation | `Generation/settings.json` | `Generation/.env` |

Generation's `config` package loads `.env` before constructing its categorized
secret objects, validates the JSON settings with Pydantic models, and exposes
`settings` and `secret_config`. Provider credentials are not part of the
non-secret settings model.

## Tests

Run the Indexing suite from its directory:

```bash
cd Indexing
pytest
```

Run Generation's unit and integration tests from the repository root:

```bash
python -m unittest discover -s Generation/tests -t . -v
```
