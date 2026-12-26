import json
import unittest

from Generation.app import app


class WebhookRouteTests(unittest.IsolatedAsyncioTestCase):
    async def request(
        self, method: str, path: str, body: bytes = b""
    ) -> tuple[int, bytes]:
        messages = []

        async def receive():
            return {"type": "http.request", "body": body, "more_body": False}

        async def send(message):
            messages.append(message)

        await app(
            {
                "type": "http",
                "asgi": {"version": "3.0"},
                "http_version": "1.1",
                "method": method,
                "scheme": "http",
                "path": path,
                "raw_path": path.encode(),
                "query_string": b"",
                "headers": [(b"content-type", b"application/json")],
            },
            receive,
            send,
        )
        return messages[0]["status"], messages[1]["body"]

    async def test_post_webhook_is_not_implemented(self):
        payload = {
            "MessageID": "message-123",
            "From": "sender@example.com",
            "To": "inbound@example.com",
            "Subject": "Hello",
            "TextBody": "Message body",
            "Attachments": [{"Name": "file.txt", "Content": "aGVsbG8="}],
        }
        status_code, body = await self.request(
            "POST", "/webhook", json.dumps(payload).encode()
        )

        self.assertEqual(status_code, 501)
        self.assertEqual(
            json.loads(body), {"detail": "Webhook processing is not implemented"}
        )

    async def test_post_webhook_rejects_non_object_json(self):
        status_code, _ = await self.request("POST", "/webhook", b'["not an email"]')

        self.assertEqual(status_code, 422)

    async def test_post_webhook_rejects_malformed_json(self):
        status_code, _ = await self.request("POST", "/webhook", b"{")

        self.assertEqual(status_code, 422)

    async def test_webhook_rejects_other_methods(self):
        status_code, _ = await self.request("GET", "/webhook")

        self.assertEqual(status_code, 405)
