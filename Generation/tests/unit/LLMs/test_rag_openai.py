import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


generation_path = str(Path(__file__).resolve().parents[3])
with (
    patch.object(sys, "path", [generation_path, *sys.path]),
    patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}, clear=True),
):
    from Generation.rag.llms.openAI import getLLM


class RagOpenAIModelTests(unittest.TestCase):
    def test_chat_request_does_not_send_invalid_service_tier(self):
        with patch.dict(
            os.environ,
            {"OPENAI_API_KEY": "test-key", "OPENAI_MODEL": "test-model"},
            clear=True,
        ):
            model = getLLM()
            client = MagicMock()
            response = client.with_raw_response.create.return_value
            response.headers = {}
            response.parse.return_value = {
                "id": "test",
                "model": "test-model",
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": "OK"},
                        "finish_reason": "stop",
                    }
                ],
            }
            model.client = client
            result = model.invoke("Hello")

        self.assertEqual(result.content, "OK")
        client.with_raw_response.create.assert_called_once()
        payload = client.with_raw_response.create.call_args.kwargs
        self.assertNotIn("service_tier", payload)
        self.assertEqual(payload["model"], "test-model")
