"""Process inbound Postmark emails through the generation pipeline."""

from html import unescape
from html.parser import HTMLParser
from typing import Any
from email_senders.gmail import send_email
from rag.pipeline.graph import graph
from utils.logger import logger


class _EmailHTMLParser(HTMLParser):
    """Convert HTML email content into readable plain text."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"br", "p", "div", "li", "tr"}:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"p", "div", "li", "tr"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _html_to_text(html_body: str) -> str:
    parser = _EmailHTMLParser()
    parser.feed(html_body)
    return unescape("".join(parser.parts)).strip()


def _postmark_email_text(payload: dict[str, Any]) -> str:
    text_body = payload.get("TextBody")
    if isinstance(text_body, str) and text_body.strip():
        body = text_body.strip()
    else:
        html_body = payload.get("HtmlBody")
        body = _html_to_text(html_body) if isinstance(html_body, str) else ""

    if not body:
        raise ValueError("Postmark payload must include TextBody or HtmlBody")

    parts = []
    sender = payload.get("From")
    recipient = payload.get("To")
    subject = payload.get("Subject")
    if isinstance(sender, str) and sender.strip():
        parts.append(f"From: {sender.strip()}")
    if isinstance(recipient, str) and recipient.strip():
        parts.append(f"To: {recipient.strip()}")
    if isinstance(subject, str) and subject.strip():
        parts.append(f"Subject: {subject.strip()}")
    parts.extend(["", body])
    return "\n".join(parts)


async def handle_inbound_email(payload: dict[str, Any]) -> dict[str, str]:
    """Generate and send an email reply to the original sender."""
    incoming_email = _postmark_email_text(payload)
    result = await graph.ainvoke({"incoming_email": incoming_email})
    generated_mail = result.get("generated_mail")
    if not isinstance(generated_mail, dict):
        raise RuntimeError("Generation pipeline returned no structured email")

    subject = generated_mail.get("subject")
    body = generated_mail.get("body")
    if not isinstance(subject, str) or not isinstance(body, str):
        raise RuntimeError("Generation pipeline returned an invalid email")

    sender = payload.get("From")
    if not isinstance(sender, str) or not sender.strip():
        raise ValueError("Postmark payload must include a sender in From")

    await send_email(to=sender.strip(), subject=subject, text_body=body)
    logger.info("services.webhook.reply_sent")
    return {"subject": subject, "body": body}