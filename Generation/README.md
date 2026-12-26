# Generation API

Requires Python 3.11 or newer. From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r Generation/requirements.txt
python Generation/server.py
```

The server listens on `127.0.0.1:8000`. `POST /webhook` accepts a Postmark
inbound email payload, runs the RAG generation pipeline, and returns the
generated email as JSON for testing. The endpoint returns a draft; it does not
send email through Postmark. OpenAPI and documentation endpoints are disabled.

For a Postman request, send `POST http://127.0.0.1:8000/webhook` with a JSON
body containing Postmark fields such as `From`, `To`, `Subject`, and `TextBody`
(or `HtmlBody`). The response contains `subject` and `body` fields.

Set `LLM_PROVIDER=openai` with `OPENAI_API_KEY`, or `LLM_PROVIDER=gemini` with
`GOOGLE_API_KEY` (or `GEMINI_API_KEY`) in `Generation/.env`. OpenAI defaults to
`gpt-6-luna`; set `OPENAI_MODEL` to choose another supported model. Gemini
defaults to `gemini-3.8-flash`; set `GEMINI_MODEL` to choose another supported
model. Model calls require provider API access and may incur charges. Do not
commit API keys.

To send mail, set `EMAIL_PROVIDER` to `gmail` or `postmark` in `Generation/.env`.
For Gmail, also set `GMAIL_EMAIL` and `GMAIL_APP_PASSWORD`. Generate an app
password for an account with 2-Step Verification; do not use your normal Google
password or commit the app password. Gmail SMTP uses TLS on port 465. For
Postmark, set `POSTMARK_SERVER_TOKEN` and `POSTMARK_SENDER_EMAIL`; optionally set
`POSTMARK_MESSAGE_STREAM`. For example, from asynchronous Generation code:

The selected sender is initialized when `email_senders` is imported, so its
provider and credentials must already be configured. `send_email` reuses that
instance; restart the process after changing the provider or credentials.

```python
from email_senders import send_email

await send_email(to="recipient@example.com", subject="Hello", text_body="Hello!")
```

Gmail's `to` and optional `reply_to` each accept one email address. HTML can be
passed as `html_body`, with or without `text_body`. SMTP failures raise exceptions;
the integration does not retry. Some failures, including timeouts and
cancellation, can leave delivery status uncertain, so check before retrying.
The webhook still returns a draft and does not send email automatically.
Gmail returns `None`; Postmark returns its SDK response. Use
`get_email_sender()` to obtain an `EmailSender` instance. Provider-specific
methods remain available for options outside the common interface.

Document retrieval uses Pinecone's async client to search up to four decomposed
queries concurrently per request. Identical queries are deduplicated after
trimming whitespace; matching is case-sensitive. Concurrent requests can
therefore increase Pinecone request rates. Await `retrieve_documents(...)` and
run the generation graph with `await graph.ainvoke(...)`. Async connections are
closed after each retrieval rather than pooled across requests.

All retrieved candidates are sent for reranking, but only up to
`RAG_CONTEXT_MAX_DOCUMENTS` results (default 5) are returned and logged. The
same setting limits context assembly; it must be a positive integer.

The retrieval and reranking completion events each log their document list
once. Other events use counts instead of repeating those lists. Document text
can also appear in assembled-context logs and exception details; protect logs
accordingly.

For deployment, run an ASGI server with the desired worker count, for example:

```bash
python -m uvicorn Generation.server:app --host 127.0.0.1 --port 8000 --workers 2
```

Run behind a TLS-terminating reverse proxy and use a process manager or
orchestrator to restart failed processes. Configure the bind address and worker
count for your deployment.

Run the unit and integration test suites from the repository root with:

```bash
python -m unittest discover -s Generation/tests -t . -v
```

Tests are grouped under `Generation/tests/unit` and
`Generation/tests/integration`. Unit tests are organized by source component,
such as `unit/routes` and `unit/errors`. Integration tests exercise the API
through its ASGI interface without starting a separate server.
