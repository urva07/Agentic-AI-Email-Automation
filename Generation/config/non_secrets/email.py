"""Non-secret email provider settings."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class GmailSMTPSettings:
    host: str
    port: int
    security: str
    timeout_seconds: int


@dataclass(frozen=True)
class GmailSettings:
    sender_email: str | None
    sender_email_env: str
    smtp: GmailSMTPSettings
    credentials_env: dict[str, str]


@dataclass(frozen=True)
class PostmarkSettings:
    sender_email: str | None
    sender_email_env: str
    message_stream: str | None
    credentials_env: dict[str, str]


@dataclass(frozen=True)
class EmailSettings:
    provider: str | None
    gmail: GmailSettings
    postmark: PostmarkSettings


def load_email_settings(raw: dict[str, Any]) -> EmailSettings:
    """Build typed email provider settings."""
    gmail = raw["gmail"]
    postmark = raw["postmark"]
    return EmailSettings(
        provider=raw["provider"],
        gmail=GmailSettings(
            sender_email=gmail["sender_email"],
            sender_email_env=gmail["sender_email_env"],
            smtp=GmailSMTPSettings(**gmail["smtp"]),
            credentials_env=gmail["credentials_env"],
        ),
        postmark=PostmarkSettings(
            sender_email=postmark["sender_email"],
            sender_email_env=postmark["sender_email_env"],
            message_stream=postmark["message_stream"],
            credentials_env=postmark["credentials_env"],
        ),
    )
