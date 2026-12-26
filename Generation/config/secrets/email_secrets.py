"""Credentials used by outbound email providers."""

import os
from dataclasses import dataclass, field


@dataclass(frozen=True, repr=False)
class EmailSecrets:
    gmail_app_password: str | None = field(default=None, repr=False)
    postmark_server_token: str | None = field(default=None, repr=False)

email_secrets = EmailSecrets(
    gmail_app_password=os.getenv("GMAIL_APP_PASSWORD"),
    postmark_server_token=os.getenv("POSTMARK_SERVER_TOKEN"),
)
