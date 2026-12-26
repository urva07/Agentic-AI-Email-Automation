"""Outbound email providers."""

import os

from config.environment import load_generation_environment
from utils.logger import logger

from .base import EmailSender
from .gmail import GmailIntegration
from .postmark import PostmarkIntegration


def get_email_sender() -> EmailSender:
    """Construct the email provider selected by EMAIL_PROVIDER."""
    load_generation_environment()
    provider = os.getenv("EMAIL_PROVIDER", "").strip().lower()
    if provider == "gmail":
        return GmailIntegration()
    if provider == "postmark":
        return PostmarkIntegration()
    logger.warning("email_senders.invalid_provider")
    raise ValueError("EMAIL_PROVIDER must be 'gmail' or 'postmark'")


_email_sender = get_email_sender()


async def send_email(
    to: str,
    subject: str,
    text_body: str | None = None,
    html_body: str | None = None,
    reply_to: str | None = None,
) -> object | None:
    """Send email using the configured provider."""
    return await _email_sender.send_email(
        to=to,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
        reply_to=reply_to,
    )


__all__ = ["EmailSender", "get_email_sender", "send_email"]
