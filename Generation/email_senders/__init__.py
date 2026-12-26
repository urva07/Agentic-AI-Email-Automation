"""Outbound email providers."""

from config import settings
from utils.logger import logger

from .base import EmailSender
from .gmail import GmailIntegration
from .postmark import PostmarkIntegration


def get_email_sender() -> EmailSender:
    """Construct the email provider selected in application settings."""
    provider = str(settings.email.get("provider") or "").strip().lower()
    if provider == "gmail":
        return GmailIntegration()
    if provider == "postmark":
        return PostmarkIntegration()
    logger.warning("email_senders.invalid_provider")
    raise ValueError("settings.email.provider must be 'gmail' or 'postmark'")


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
