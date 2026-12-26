import os
import unittest
from unittest.mock import patch

from langchain_openai import ChatOpenAI
from openai import OpenAIError

from Generation.LLMs.openAI import create_openai_llm


class OpenAIModelTests(unittest.TestCase):
    def test_creates_chat_model_from_environment(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}, clear=True):
            model = create_openai_llm()

        self.assertIsInstance(model, ChatOpenAI)
        self.assertEqual(model.model_name, "gpt-6.2-sol")
        self.assertTrue(model.use_responses_api)

    def test_missing_api_key_is_reported(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex((ValueError, OpenAIError), "OPENAI_API_KEY"):
                create_openai_llm()
