import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch


generation_path = str(Path(__file__).resolve().parents[3])
with (
    patch.object(sys, "path", [generation_path, *sys.path]),
    patch.dict(
        os.environ,
        {
            "EMAIL_PROVIDER": "gmail",
            "GMAIL_EMAIL": "sender@example.com",
            "GMAIL_APP_PASSWORD": "test-password",
        },
        clear=True,
    ),
):
    from Generation import email_senders
    from Generation.email_senders.gmail import GmailIntegration
    from Generation.email_senders.postmark import PostmarkIntegration


class EmailSenderTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        environment = patch.object(email_senders, "load_generation_environment")
        environment.start()
        self.addCleanup(environment.stop)

    def test_sender_interface_is_abstract_and_implemented_by_both_providers(self):
        with self.assertRaises(TypeError):
            email_senders.EmailSender()
        self.assertTrue(issubclass(GmailIntegration, email_senders.EmailSender))
        self.assertTrue(issubclass(PostmarkIntegration, email_senders.EmailSender))

    def test_import_initializes_sender_for_each_provider(self):
        code = """
import asyncio
import os
import dotenv
from unittest.mock import AsyncMock, patch
dotenv.load_dotenv = lambda *args, **kwargs: False
import email_senders
expected = {'gmail': 'GmailIntegration', 'postmark': 'PostmarkIntegration'}
assert type(email_senders._email_sender).__name__ == expected[os.environ['EMAIL_PROVIDER']]
mock_send = AsyncMock(return_value='sent')
with patch.object(email_senders._email_sender, 'send_email', mock_send), \\
     patch.object(email_senders, 'get_email_sender', side_effect=AssertionError('recreated sender')):
    for _ in range(2):
        assert asyncio.run(email_senders.send_email('to@example.com', 'subject', 'body')) == 'sent'
assert mock_send.await_count == 2
"""
        for provider, credentials in (
            ("gmail", {"GMAIL_EMAIL": "sender@example.com", "GMAIL_APP_PASSWORD": "test-password"}),
            ("postmark", {"POSTMARK_SERVER_TOKEN": "test-token", "POSTMARK_SENDER_EMAIL": "sender@example.com"}),
        ):
            with self.subTest(provider=provider):
                result = subprocess.run(
                    [sys.executable, "-c", code],
                    cwd=generation_path,
                    env={"PYTHONDONTWRITEBYTECODE": "1", "EMAIL_PROVIDER": provider, **credentials},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_import_requires_provider_and_credentials(self):
        code = """
import dotenv
dotenv.load_dotenv = lambda *args, **kwargs: False
import email_senders
"""
        for environment, message in (
            ({}, "EMAIL_PROVIDER"),
            ({"EMAIL_PROVIDER": "other"}, "EMAIL_PROVIDER"),
            ({"EMAIL_PROVIDER": "gmail"}, "GMAIL_EMAIL"),
            ({"EMAIL_PROVIDER": "postmark"}, "POSTMARK_SERVER_TOKEN"),
        ):
            with self.subTest(environment=environment):
                result = subprocess.run(
                    [sys.executable, "-c", code],
                    cwd=generation_path,
                    env={"PYTHONDONTWRITEBYTECODE": "1", **environment},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)

    def test_pinecone_import_does_not_require_email_configuration(self):
        code = """
import dotenv
dotenv.load_dotenv = lambda *args, **kwargs: False
from integrations.pinecone import PineconeIntegration
"""
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=generation_path,
            env={"PYTHONDONTWRITEBYTECODE": "1"},
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    async def test_gmail_selection_and_common_send(self):
        with (
            patch.dict(
                os.environ,
                {
                    "EMAIL_PROVIDER": " Gmail ",
                    "GMAIL_EMAIL": "sender@example.com",
                    "GMAIL_APP_PASSWORD": "test-password",
                },
                clear=True,
            ),
            patch("Generation.email_senders.gmail.smtplib.SMTP_SSL") as smtp,
        ):
            smtp.return_value.__enter__.return_value.send_message.return_value = {}
            sender = email_senders.get_email_sender()
            self.assertIsInstance(sender, GmailIntegration)
            with patch.object(email_senders, "_email_sender", sender):
                result = await email_senders.send_email(
                    to="recipient@example.com",
                    subject="Hello",
                    text_body="body",
                    reply_to="reply@example.com",
                )
        self.assertIsNone(result)
        server = smtp.return_value.__enter__.return_value
        server.login.assert_called_once_with("sender@example.com", "test-password")
        message = server.send_message.call_args.args[0]
        self.assertEqual(str(message["To"]), "recipient@example.com")
        self.assertEqual(str(message["Reply-To"]), "reply@example.com")

    async def test_postmark_selection_and_common_send(self):
        client = MagicMock()
        client.__aenter__.return_value = client
        client.outbound.send = AsyncMock(return_value={"message_id": "test"})
        with (
            patch.dict(
                os.environ,
                {
                    "EMAIL_PROVIDER": "postmark",
                    "POSTMARK_SERVER_TOKEN": "test-token",
                    "POSTMARK_SENDER_EMAIL": "sender@example.com",
                    "POSTMARK_MESSAGE_STREAM": "outbound",
                },
                clear=True,
            ),
            patch(
                "Generation.email_senders.postmark.postmark.ServerClient",
                return_value=client,
            ) as server_client,
        ):
            sender = email_senders.get_email_sender()
            self.assertIsInstance(sender, PostmarkIntegration)
            with patch.object(email_senders, "_email_sender", sender):
                result = await email_senders.send_email(
                    to="recipient@example.com", subject="Hello", text_body="body"
                )
        self.assertEqual(result, {"message_id": "test"})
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

    def test_requires_valid_provider(self):
        for value in (None, "", "other"):
            with self.subTest(provider=value):
                environment = {} if value is None else {"EMAIL_PROVIDER": value}
                with patch.dict(os.environ, environment, clear=True):
                    with self.assertRaisesRegex(ValueError, "EMAIL_PROVIDER"):
                        email_senders.get_email_sender()

    def test_requires_selected_provider_credentials(self):
        for provider, setting in (
            ("gmail", "GMAIL_EMAIL"),
            ("postmark", "POSTMARK_SERVER_TOKEN"),
        ):
            with self.subTest(provider=provider):
                with patch.dict(os.environ, {"EMAIL_PROVIDER": provider}, clear=True):
                    with self.assertRaisesRegex(ValueError, setting):
                        email_senders.get_email_sender()
