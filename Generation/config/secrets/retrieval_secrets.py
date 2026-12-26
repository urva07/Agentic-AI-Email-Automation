"""Credentials used by document retrieval services."""

import os
from dataclasses import dataclass, field


@dataclass(frozen=True, repr=False)
class RetrievalSecrets:
    pinecone_api_key: str | None = field(default=None, repr=False)

retrieval_secrets = RetrievalSecrets(
    pinecone_api_key=os.getenv("PINECONE_API_KEY"),
)
