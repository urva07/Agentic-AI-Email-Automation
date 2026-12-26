import importlib
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch


class PostmarkIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_sender_remains_usable_from_new_package(self):
        generation_path = str(Path(__file__).resolve().parents[3])
        client = MagicMock()
        client.__aenter__.return_value = client
        client.outbound.send = AsyncMock(return_value={"message_id": "test"})

        with (
            patch.dict(sys.modules),
            patch.object(sys, "path", [generation_path, *sys.path]),
            patch.dict(
                os.environ,
                {
                    "EMAIL_PROVIDER": "postmark",
                    "POSTMARK_SERVER_TOKEN": "test-token",
                    "POSTMARK_SENDER_EMAIL": "sender@example.com",
                },
            ),
        ):
            postmark = importlib.import_module("Generation.email_senders.postmark")
            integration = postmark.PostmarkIntegration(
                server_token="test-token", sender="sender@example.com"
            )
            with (
                patch.object(
                    postmark, "PostmarkIntegration", return_value=integration
                ) as sender,
                patch.object(
                    postmark.postmark, "ServerClient", return_value=client
                ) as server_client,
            ):
                result = await postmark.send_email(
                    to="recipient@example.com",
                    subject="Hello",
                    text_body="body",
                    message_stream="outbound",
                )

        self.assertEqual(result, {"message_id": "test"})
        sender.assert_called_once_with()
        server_client.assert_called_once_with("test-token")
        client.outbound.send.assert_awaited_once_with(
            {
                "sender": "sender@example.com",
                "to": "recipient@example.com",
                "subject": "Hello",
                "text_body": "body",
                "message_stream": "outbound",
            }
        )
