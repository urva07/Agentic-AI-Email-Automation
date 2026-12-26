"""Common interface for outbound email providers."""

from abc import ABC, abstractmethod


class EmailSender(ABC):
    """Send an email using a configured provider."""

    @abstractmethod
    async def send_email(
        self,
        to: str,
        subject: str,
        text_body: str | None = None,
        html_body: str | None = None,
        reply_to: str | None = None,
    ) -> object | None:
        """Send an email and return the provider's response, if any."""
        raise NotImplementedError
