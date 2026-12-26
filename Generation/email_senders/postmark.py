"""Send email through Postmark."""

import os
from typing import Any

import postmark

from config.environment import load_generation_environment

from .base import EmailSender


load_generation_environment()


class PostmarkIntegration(EmailSender):
    """Send outbound email through Postmark's Server API."""

    def __init__(
        self,
        server_token: str | None = None,
        sender: str | None = None,
    ) -> None:
        self.server_token = server_token or os.getenv("POSTMARK_SERVER_TOKEN")
        self.sender = sender or os.getenv("POSTMARK_SENDER_EMAIL")
        if not self.server_token:
            raise ValueError("POSTMARK_SERVER_TOKEN is required")
        if not self.sender:
            raise ValueError("POSTMARK_SENDER_EMAIL is required")

    async def send_email(
        self,
        to: str,
        subject: str,
        text_body: str | None = None,
        html_body: str | None = None,
        reply_to: str | None = None,
        message_stream: str | None = None,
    ) -> Any:
        """Send one email and return Postmark's SDK response object."""
        if not to.strip():
            raise ValueError("to must be a non-empty email address")
        if not subject.strip():
            raise ValueError("subject must be non-empty")
        if not (text_body and text_body.strip()) and not (
            html_body and html_body.strip()
        ):
            raise ValueError("text_body or html_body must be provided")

        message: dict[str, Any] = {
            "sender": self.sender,
            "to": to.strip(),
            "subject": subject.strip(),
        }
        if text_body is not None:
            message["text_body"] = text_body
        if html_body is not None:
            message["html_body"] = html_body
        if reply_to:
            message["reply_to"] = reply_to
        selected_stream = message_stream or os.getenv("POSTMARK_MESSAGE_STREAM")
        if selected_stream:
            message["message_stream"] = selected_stream

        async with postmark.ServerClient(self.server_token) as client:
            return await client.outbound.send(message)


client = PostmarkIntegration()


async def send_email(
    to: str,
    subject: str,
    text_body: str | None = None,
    html_body: str | None = None,
    reply_to: str | None = None,
    message_stream: str | None = None,
) -> Any:
    """Module-level API for sending one email through Postmark."""
    return await client.send_email(
        to=to,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
        reply_to=reply_to,
        message_stream=message_stream,
    )