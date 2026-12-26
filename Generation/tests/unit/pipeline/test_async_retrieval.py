import os
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, call, patch

from langchain_core.messages import AIMessage


class AsyncRetrievalPipelineTests(unittest.IsolatedAsyncioTestCase):
    async def test_reranking_limits_output_to_configured_context_size(self):
        generation_path = str(Path(__file__).resolve().parents[3])
        with patch.dict(sys.modules), patch.object(
            sys, "path", [generation_path, *sys.path]
        ):
            with patch("rag.llms.getLLM"):
                from integrations.pinecone import PineconeIntegration
                from rag.pipeline.context_assembly import context_assembly
                from rag.pipeline.reranking import reranking

            for setting, candidate_count, expected_count in [
                (None, 8, 5),
                ("7", 8, 7),
                ("7", 3, 3),
            ]:
                with self.subTest(setting=setting, candidate_count=candidate_count):
                    documents = [
                        {"id": str(i), "metadata": {"content": f"document {i}"}}
                        for i in range(candidate_count)
                    ]
                    integration = PineconeIntegration.__new__(PineconeIntegration)
                    integration.client = Mock()

                    def respond(**kwargs):
                        return {
                            "data": [
                                {"index": i, "score": 1.0 - i / 10}
                                for i in range(kwargs["top_n"])
                            ]
                        }

                    integration.client.inference.rerank.side_effect = respond
                    with patch.dict(os.environ), patch(
                        "rag.pipeline.reranking.rerank_documents",
                        side_effect=integration.rerank_documents,
                    ):
                        os.environ.pop("RAG_CONTEXT_MAX_DOCUMENTS", None)
                        os.environ["RAG_CONTEXT_MAX_CHARS"] = "12000"
                        if setting is not None:
                            os.environ["RAG_CONTEXT_MAX_DOCUMENTS"] = setting
                        result = reranking(
                            {"incoming_email": "email", "retrieved_documents": documents}
                        )
                        context = context_assembly(result)

                    api_call = integration.client.inference.rerank.call_args.kwargs
                    self.assertEqual(
                        api_call["documents"],
                        [{"content": f"document {i}"} for i in range(candidate_count)],
                    )
                    self.assertEqual(api_call["top_n"], expected_count)
                    self.assertEqual(
                        [document["id"] for document in result["reranked_documents"]],
                        [str(i) for i in range(expected_count)],
                    )
                    self.assertEqual(
                        context["context"],
                        "\n\n".join(
                            f"[Source {i + 1}: {i}]\ndocument {i}"
                            for i in range(expected_count)
                        ),
                    )

    async def test_invalid_context_document_limit_fails_before_reranking(self):
        generation_path = str(Path(__file__).resolve().parents[3])
        with patch.dict(sys.modules), patch.object(
            sys, "path", [generation_path, *sys.path]
        ):
            with patch("rag.llms.getLLM"):
                from rag.pipeline.reranking import reranking

            for setting in ("0", "not-a-number"):
                with self.subTest(setting=setting):
                    with (
                        patch.dict(os.environ, {"RAG_CONTEXT_MAX_DOCUMENTS": setting}),
                        patch("rag.pipeline.reranking.rerank_documents") as rerank,
                        patch("rag.pipeline.reranking.logger") as logger,
                    ):
                        with self.assertRaisesRegex(
                            ValueError, "RAG_CONTEXT_MAX_DOCUMENTS"
                        ):
                            reranking(
                                {
                                    "incoming_email": "email",
                                    "retrieved_documents": [{"id": "1"}],
                                }
                            )
                        rerank.assert_not_called()
                        logger.exception.assert_called_once()

    async def test_retrieval_logs_documents_once_with_counts_and_duration(self):
        generation_path = str(Path(__file__).resolve().parents[3])
        queries = ["private query"]
        documents = [{"id": "1", "metadata": {"content": "private document"}}]
        with patch.dict(sys.modules), patch.object(
            sys, "path", [generation_path, *sys.path]
        ):
            with patch("rag.llms.getLLM"):
                from rag.pipeline.retrieval import retrieval

            with (
                patch("rag.pipeline.retrieval.logger") as logger,
                patch("rag.pipeline.retrieval.time", create=True) as clock,
                patch(
                    "rag.pipeline.retrieval.retrieve_documents",
                    new_callable=AsyncMock,
                    return_value=documents,
                ) as retrieve,
            ):
                clock.perf_counter.side_effect = [1.0, 1.25, 2.0, 2.5]
                result = await retrieval({"decomposed_queries": queries})
                self.assertEqual(result, {"retrieved_documents": documents})
                retrieve.assert_awaited_once_with(queries)
                self.assertEqual(
                    logger.info.call_args_list,
                    [
                        call("pipeline.retrieval.started", query_count=1),
                        call(
                            "pipeline.retrieval.completed",
                            query_count=1,
                            document_count=1,
                            duration_ms=250.0,
                            retrieved_documents=documents,
                        ),
                    ],
                )

                retrieve.side_effect = RuntimeError("search failed")
                with self.assertRaisesRegex(RuntimeError, "search failed"):
                    await retrieval({"decomposed_queries": queries})
                logger.exception.assert_called_once_with(
                    "pipeline.retrieval.failed",
                    query_count=1,
                    duration_ms=500.0,
                )

    async def test_document_lists_are_logged_once_through_pipeline(self):
        generation_path = str(Path(__file__).resolve().parents[3])
        retrieved = [{"id": "1", "metadata": {"content": "document"}}]
        reranked = [{**retrieved[0], "rerank_score": 0.9}]
        logger = Mock()
        with patch.dict(sys.modules), patch.object(
            sys, "path", [generation_path, *sys.path]
        ):
            with patch("rag.llms.getLLM"):
                from rag.pipeline.context_assembly import context_assembly
                from rag.pipeline.reranking import reranking
                from rag.pipeline.retrieval import retrieval

            with (
                patch("rag.pipeline.retrieval.logger", logger),
                patch("rag.pipeline.reranking.logger", logger),
                patch("rag.pipeline.context_assembly.logger", logger),
                patch(
                    "rag.pipeline.retrieval.retrieve_documents",
                    new_callable=AsyncMock,
                    return_value=retrieved,
                ),
                patch(
                    "rag.pipeline.reranking.rerank_documents", return_value=reranked
                ),
            ):
                state = {"incoming_email": "email", "decomposed_queries": ["query"]}
                state.update(await retrieval(state))
                state.update(reranking(state))
                context = context_assembly(state)

        self.assertIn("document", context["context"])
        self.assertEqual(
            [
                event.kwargs["retrieved_documents"]
                for event in logger.mock_calls
                if "retrieved_documents" in event.kwargs
            ],
            [retrieved],
        )
        self.assertEqual(
            [
                event.kwargs["reranked_documents"]
                for event in logger.mock_calls
                if "reranked_documents" in event.kwargs
            ],
            [reranked],
        )

    async def test_error_logs_do_not_repeat_document_lists(self):
        generation_path = str(Path(__file__).resolve().parents[3])
        documents = [{"id": "1", "metadata": {"content": "document"}}]
        logger = Mock()
        with patch.dict(sys.modules), patch.object(
            sys, "path", [generation_path, *sys.path]
        ):
            with patch("rag.llms.getLLM"):
                from rag.pipeline.context_assembly import context_assembly
                from rag.pipeline.reranking import reranking

            with (
                patch("rag.pipeline.reranking.logger", logger),
                patch("rag.pipeline.context_assembly.logger", logger),
                patch(
                    "rag.pipeline.reranking.rerank_documents",
                    side_effect=RuntimeError("rerank failed"),
                ),
            ):
                with self.assertRaisesRegex(ValueError, "incoming_email"):
                    reranking({"retrieved_documents": documents})
                with self.assertRaisesRegex(RuntimeError, "rerank failed"):
                    reranking(
                        {"retrieved_documents": documents, "incoming_email": "email"}
                    )
                with self.assertRaisesRegex(ValueError, "no text content"):
                    context_assembly({"reranked_documents": [{"id": "1"}]})

        logger.warning.assert_called_once_with(
            "pipeline.reranking.invalid_input", document_count=1
        )
        self.assertEqual(
            logger.exception.call_args_list,
            [
                call("pipeline.reranking.failed", query="email", document_count=1),
                call("pipeline.context_assembly.failed", document_count=1),
            ],
        )

    async def test_webhook_graph_awaits_retrieval(self):
        generation_path = str(Path(__file__).resolve().parents[3])
        with patch.dict(sys.modules), patch.object(
            sys, "path", [generation_path, *sys.path]
        ):
            with patch("rag.llms.getLLM"):
                from Generation.services.webhook import handle_inbound_email

            with (
                patch(
                    "rag.pipeline.query_processing.query_decomposer_graph.invoke",
                    return_value={"messages": [AIMessage(content='["query"]')]},
                ),
                patch(
                    "rag.pipeline.retrieval.retrieve_documents",
                    new_callable=AsyncMock,
                    return_value=[],
                ) as retrieve,
                patch(
                    "rag.pipeline.llm_generation.mail_generation_node",
                    return_value={"mail": {"subject": "Reply", "body": "Hello"}},
                ),
            ):
                result = await handle_inbound_email({"TextBody": "Incoming email"})

        retrieve.assert_awaited_once_with(["query"])
        self.assertEqual(result, {"subject": "Reply", "body": "Hello"})
