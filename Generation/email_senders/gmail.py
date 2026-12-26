"""Send email through Gmail SMTP."""

import asyncio
import smtplib
import ssl
from email.errors import HeaderParseError
from email.headerregistry import Address
from email.message import EmailMessage

from config import secret_config, settings
from utils.logger import logger

from .base import EmailSender


def _email_address(value: str, field: str) -> Address:
    if not isinstance(value, str) or not value.strip():
        logger.warning("integrations.gmail.invalid_address", field=field)
        raise ValueError(f"{field} must be a valid email address")
    try:
        return Address(addr_spec=value.strip())
    except (ValueError, HeaderParseError) as error:
        logger.warning("integrations.gmail.invalid_address", field=field)
        raise ValueError(f"{field} must be a valid email address") from error


class GmailIntegration(EmailSender):
    """Send outbound email through Gmail SMTP using an app password."""

    def __init__(
        self,
        sender: str | None = None,
        app_password: str | None = None,
    ) -> None:
        gmail_config = settings.email.get("gmail") or {}
        sender = sender or gmail_config.get("sender_email")
        app_password = app_password or secret_config.email.gmail_app_password
        if not sender:
            logger.warning("integrations.gmail.missing_sender")
            raise ValueError("GMAIL_EMAIL is required")
        if not app_password or not app_password.strip():
            logger.warning("integrations.gmail.missing_app_password")
            raise ValueError("GMAIL_APP_PASSWORD is required")
        self.sender = _email_address(sender, "sender")
        self._app_password = app_password
        self.smtp_config = gmail_config.get("smtp") or {}
        if self.smtp_config.get("security", "SSL").upper() != "SSL":
            raise ValueError("Gmail SMTP currently requires SSL security")

    async def send_email(
        self,
        to: str,
        subject: str,
        text_body: str | None = None,
        html_body: str | None = None,
        reply_to: str | None = None,
    ) -> None:
        """Send one email or raise an exception if SMTP delivery fails."""
        recipient = _email_address(to, "to")
        if (
            not isinstance(subject, str)
            or not subject.strip()
            or "\r" in subject
            or "\n" in subject
        ):
            logger.warning("integrations.gmail.invalid_subject")
            raise ValueError("subject must be a non-empty single-line string")
        if text_body is not None and not isinstance(text_body, str):
            logger.warning("integrations.gmail.invalid_text_body")
            raise ValueError("text_body must be a string")
        if html_body is not None and not isinstance(html_body, str):
            logger.warning("integrations.gmail.invalid_html_body")
            raise ValueError("html_body must be a string")
        if not (text_body and text_body.strip()) and not (
            html_body and html_body.strip()
        ):
            logger.warning("integrations.gmail.missing_body")
            raise ValueError("text_body or html_body must be provided")

        message = EmailMessage()
        message["From"] = self.sender
        message["To"] = recipient
        message["Subject"] = subject.strip()
        if reply_to is not None:
            message["Reply-To"] = _email_address(reply_to, "reply_to")
        if text_body and text_body.strip():
            message.set_content(text_body)
            if html_body and html_body.strip():
                message.add_alternative(html_body, subtype="html")
        else:
            message.set_content(html_body, subtype="html")

        try:
            await asyncio.to_thread(self._send_message, message)
        except (smtplib.SMTPException, OSError):
            logger.exception("integrations.gmail.send_failed")
            raise
        logger.info("integrations.gmail.email_sent")

    def _send_message(self, message: EmailMessage) -> None:
        with smtplib.SMTP_SSL(
            self.smtp_config.get("host", "smtp.gmail.com"),
            self.smtp_config.get("port", 465),
            timeout=self.smtp_config.get("timeout_seconds", 30),
            context=ssl.create_default_context(),
        ) as client:
            client.login(self.sender.addr_spec, self._app_password)
            refused = client.send_message(message)
            if refused:
                raise smtplib.SMTPRecipientsRefused(refused)


async def send_email(
    to: str,
    subject: str,
    text_body: str | None = None,
    html_body: str | None = None,
    reply_to: str | None = None,
) -> None:
    """Module-level API for sending one email through Gmail."""
    await GmailIntegration().send_email(
        to=to,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
        reply_to=reply_to,
    )
