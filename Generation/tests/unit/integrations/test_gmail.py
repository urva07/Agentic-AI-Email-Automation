import os
import smtplib
import ssl
import sys
import threading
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
    ),
):
    from Generation.integrations import GmailIntegration as ExportedGmailIntegration
    from Generation.integrations import send_gmail
    from Generation.email_senders.gmail import GmailIntegration, send_email


class GmailIntegrationTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        smtp_patch = patch("Generation.email_senders.gmail.smtplib.SMTP_SSL")
        self.smtp = smtp_patch.start()
        self.addCleanup(smtp_patch.stop)
        self.server = self.smtp.return_value.__enter__.return_value
        self.server.send_message.return_value = {}

    def test_existing_package_exports_remain_available(self):
        self.assertIs(ExportedGmailIntegration, GmailIntegration)
        self.assertIs(send_gmail, send_email)

    async def test_sends_plain_and_html_with_verified_tls(self):
        thread_ids = []

        def send_message(message):
            self.assertEqual(str(message["Subject"]), "Subject")
            thread_ids.append(threading.get_ident())
            return {}

        self.server.send_message.side_effect = send_message
        with patch.dict(
            os.environ,
            {
                "GMAIL_EMAIL": "sender@example.com",
                "GMAIL_APP_PASSWORD": "test-password",
            },
            clear=True,
        ):
            integration = GmailIntegration()
            await integration.send_email(
                to=" recipient@example.com ",
                subject=" Subject ",
                text_body="Plain text",
                html_body="<p>HTML</p>",
                reply_to="reply@example.com",
            )

        self.server.login.assert_called_once_with("sender@example.com", "test-password")
        self.assertNotEqual(thread_ids[0], threading.get_ident())
        self.assertEqual(self.smtp.call_args.args, ("smtp.gmail.com", 465))
        self.assertEqual(self.smtp.call_args.kwargs["timeout"], 30)
        context = self.smtp.call_args.kwargs["context"]
        self.assertIsInstance(context, ssl.SSLContext)
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        message = self.server.send_message.call_args.args[0]
        self.assertEqual(str(message["From"]), "sender@example.com")
        self.assertEqual(str(message["To"]), "recipient@example.com")
        self.assertEqual(str(message["Subject"]), "Subject")
        self.assertEqual(str(message["Reply-To"]), "reply@example.com")
        self.assertEqual(
            message.get_body(preferencelist=("plain",)).get_content().strip(),
            "Plain text",
        )
        self.assertEqual(
            message.get_body(preferencelist=("html",)).get_content().strip(),
            "<p>HTML</p>",
        )
        self.smtp.return_value.__exit__.assert_called_once()

    async def test_sends_plain_text_only(self):
        integration = GmailIntegration("sender@example.com", "test-password")
        await integration.send_email(
            to="recipient@example.com", subject="Hello", text_body="Plain text"
        )
        message = self.server.send_message.call_args.args[0]
        self.assertEqual(message.get_content_type(), "text/plain")
        self.assertEqual(message.get_content().strip(), "Plain text")

    async def test_sends_html_only(self):
        integration = GmailIntegration("sender@example.com", "test-password")
        await integration.send_email(
            to="recipient@example.com", subject="Hello", html_body="<p>Hello</p>"
        )
        message = self.server.send_message.call_args.args[0]
        self.assertEqual(message.get_content_type(), "text/html")
        self.assertEqual(message.get_content().strip(), "<p>Hello</p>")

    async def test_rejects_invalid_input_without_connecting(self):
        integration = GmailIntegration("sender@example.com", "test-password")
        cases = [
            {"to": "", "subject": "Hello", "text_body": "body"},
            {
                "to": "a@example.com, b@example.com",
                "subject": "Hello",
                "text_body": "body",
            },
            {
                "to": "a@example.com\nBcc: b@example.com",
                "subject": "Hello",
                "text_body": "body",
            },
            {
                "to": "a@example.com",
                "subject": "Hello\nBcc: b@example.com",
                "text_body": "body",
            },
            {"to": "a@example.com", "subject": "Hello", "text_body": " "},
            {
                "to": "a@example.com",
                "subject": "Hello",
                "text_body": "body",
                "reply_to": "invalid",
            },
            {
                "to": "a@example.com",
                "subject": "Hello",
                "text_body": "body",
                "reply_to": "",
            },
        ]
        for kwargs in cases:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    await integration.send_email(**kwargs)
        self.smtp.assert_not_called()

    def test_requires_credentials(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, "GMAIL_EMAIL"):
                GmailIntegration()
            with self.assertRaisesRegex(ValueError, "GMAIL_APP_PASSWORD"):
                GmailIntegration(sender="sender@example.com")

    async def test_smtp_failures_are_reported(self):
        integration = GmailIntegration("sender@example.com", "test-password")
        self.server.login.side_effect = smtplib.SMTPAuthenticationError(535, b"rejected")
        with patch("Generation.email_senders.gmail.logger") as logger:
            with self.assertRaises(smtplib.SMTPAuthenticationError):
                await integration.send_email(
                    to="recipient@example.com", subject="Hello", text_body="body"
                )
            logger.exception.assert_called_once_with("integrations.gmail.send_failed")
        self.server.send_message.assert_not_called()

    async def test_rejected_recipient_is_not_reported_as_success(self):
        integration = GmailIntegration("sender@example.com", "test-password")
        self.server.send_message.return_value = {
            "recipient@example.com": (550, b"rejected")
        }
        with patch("Generation.email_senders.gmail.logger") as logger:
            with self.assertRaises(smtplib.SMTPRecipientsRefused):
                await integration.send_email(
                    to="recipient@example.com", subject="Hello", text_body="body"
                )
            logger.exception.assert_called_once_with("integrations.gmail.send_failed")
            logger.info.assert_not_called()

    async def test_module_level_api(self):
        integration = MagicMock()
        integration.send_email = AsyncMock()
        with patch(
            "Generation.email_senders.gmail.GmailIntegration",
            return_value=integration,
        ):
            await send_email(
                to="recipient@example.com", subject="Hello", text_body="body"
            )
        integration.send_email.assert_awaited_once_with(
            to="recipient@example.com",
            subject="Hello",
            text_body="body",
            html_body=None,
            reply_to=None,
        )


if __name__ == "__main__":
    unittest.main()
