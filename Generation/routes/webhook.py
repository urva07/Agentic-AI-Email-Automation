"""Webhook endpoint."""

from typing import Any

from fastapi import APIRouter

if __package__ == "routes":
    from controllers.webhook import receive_inbound_email
else:
    from ..controllers.webhook import receive_inbound_email


router = APIRouter()


@router.post("/webhook")
async def receive_webhook(payload: dict[str, Any]) -> dict[str, str]:
    return await receive_inbound_email(payload)
