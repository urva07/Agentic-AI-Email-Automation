import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from langchain_core.messages import AIMessage, HumanMessage


class QueryDecomposerNodeTests(unittest.TestCase):
    def test_formats_latest_question_and_returns_model_response(self):
        generation_path = str(Path(__file__).resolve().parents[4])
        response = AIMessage(content="A decomposed question")

        with patch.dict(sys.modules), patch.object(
            sys, "path", [generation_path, *sys.path]
        ):
            with patch("llms.openAI.getLLM") as get_llm:
                from Generation.rag.agents.queryDecomposer.node import chatbot_node

                get_llm.return_value.invoke.return_value = response
                result = chatbot_node(
                    {"messages": [
                        HumanMessage(content="Earlier question"),
                        HumanMessage(content="How do we automate email triage?"),
                    ]}
                )

                messages = get_llm.return_value.invoke.call_args.args[0]
                self.assertEqual(
                    [message.type for message in messages], ["system", "human"]
                )
                self.assertIn("query decomposition assistant", messages[0].content)
                self.assertEqual(
                    messages[1].content,
                    "Decompose this question: How do we automate email triage?",
                )
                self.assertEqual(result, {"messages": [response]})
