"""HTTP controller for inbound Postmark emails."""

from typing import Any

from fastapi import HTTPException, status

from services.webhook import handle_inbound_email


async def receive_inbound_email(payload: dict[str, Any]) -> dict[str, str]:
    try:
        return await handle_inbound_email(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
