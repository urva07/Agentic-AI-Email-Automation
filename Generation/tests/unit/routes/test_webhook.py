import unittest
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException

from Generation.controllers.webhook import receive_inbound_email
from Generation.routes.webhook import receive_webhook


class WebhookHandlerTests(unittest.IsolatedAsyncioTestCase):
    async def test_receive_webhook_passes_full_payload_to_controller(self):
        payload = {
            "MessageID": "message-123",
            "From": "sender@example.com",
            "Attachments": [{"Name": "file.txt", "Content": "aGVsbG8="}],
        }
        with patch(
            "Generation.routes.webhook.receive_inbound_email", new_callable=AsyncMock
        ) as controller:
            await receive_webhook(payload)

        controller.assert_awaited_once_with(payload)

    async def test_controller_passes_full_payload_to_service(self):
        payload = {
            "MessageID": "message-123",
            "HtmlBody": "<p>Hello</p>",
            "Attachments": [{"Name": "file.txt", "Content": "aGVsbG8="}],
        }
        with patch(
            "Generation.controllers.webhook.handle_inbound_email",
            new_callable=AsyncMock,
        ) as service:
            await receive_inbound_email(payload)

        service.assert_awaited_once_with(payload)

    async def test_receive_webhook_is_not_implemented(self):
        with self.assertRaises(HTTPException) as exception:
            await receive_webhook({"MessageID": "message-123"})

        self.assertEqual(exception.exception.status_code, 501)
        self.assertEqual(
            exception.exception.detail, "Webhook processing is not implemented"
        )