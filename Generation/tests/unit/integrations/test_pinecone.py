import asyncio
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch


generation_path = str(Path(__file__).resolve().parents[3])
with patch.object(sys, "path", [generation_path, *sys.path]):
    from Generation.integrations.pinecone import PineconeIntegration, retrieve_documents


def _match(record_id, score, content):
    return SimpleNamespace(
        id=record_id,
        score=score,
        to_dict=lambda: {
            "_id": record_id,
            "_score": score,
            "chunk_text": content,
        },
    )


class PineconeRetrievalTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.integration = PineconeIntegration.__new__(PineconeIntegration)
        self.integration.api_key = "test-key"
        self.integration.default_top_k = 10
        self.integration.namespace = "default"
        self.integration.content_field = "chunk_text"
        self.integration.index = SimpleNamespace(host="https://index.example.test")

        self.index = MagicMock()
        self.index.__aenter__.return_value = self.index
        self.index.documents.search = AsyncMock()
        self.client = MagicMock()
        self.client.__aenter__.return_value = self.client
        self.client.index = AsyncMock(return_value=self.index)
        client_patch = patch(
            "Generation.integrations.pinecone.AsyncPinecone", return_value=self.client
        )
        self.client_factory = client_patch.start()
        self.addCleanup(client_patch.stop)

    async def test_searches_concurrently_and_merges_in_query_order(self):
        all_started = asyncio.Event()
        second_completed = asyncio.Event()
        started = 0
        responses = {
            "first": [_match("shared", 0.8, "first"), _match("improved", 0.3, "old")],
            "second": [_match("shared", 0.8, "second"), _match("improved", 0.9, "new")],
            "third": [_match("third", 0.5, "third")],
            "fourth": [_match("fourth", 0.5, "fourth")],
        }

        async def search(**kwargs):
            nonlocal started
            query = kwargs["score_by"][0]["query"]
            started += 1
            if started == 4:
                all_started.set()
            await asyncio.wait_for(all_started.wait(), timeout=3)
            if query == "first":
                await asyncio.wait_for(second_completed.wait(), timeout=3)
            if query == "second":
                second_completed.set()
            return SimpleNamespace(matches=responses[query])

        self.index.documents.search.side_effect = search
        metadata_filter = {"source": {"$eq": "docs"}}
        result = await self.integration.retrieve_documents(
            [" first ", "second", "third", "fourth"],
            top_k=3,
            namespace="selected",
            metadata_filter=metadata_filter,
        )

        self.assertEqual(
            [(doc["id"], doc["score"], doc["metadata"]["content"]) for doc in result],
            [
                ("improved", 0.9, "new"),
                ("shared", 0.8, "first"),
                ("third", 0.5, "third"),
                ("fourth", 0.5, "fourth"),
            ],
        )
        self.client_factory.assert_called_once_with(api_key="test-key")
        self.client.index.assert_awaited_once_with(host="https://index.example.test")
        self.index.__aexit__.assert_awaited_once()
        self.client.__aexit__.assert_awaited_once()
        calls = self.index.documents.search.await_args_list
        self.assertEqual(len(calls), 4)
        for call in calls:
            self.assertEqual(call.kwargs["top_k"], 3)
            self.assertEqual(call.kwargs["namespace"], "selected")
            self.assertEqual(call.kwargs["filter"], metadata_filter)
            self.assertIn("chunk_text", call.kwargs["include_fields"])

    async def test_deduplicates_trimmed_queries_preserving_order_and_case(self):
        async def search(**kwargs):
            query = kwargs["score_by"][0]["query"]
            return SimpleNamespace(matches=[_match(query, 0.5, query)])

        self.index.documents.search.side_effect = search
        result = await self.integration.retrieve_documents(
            [" first ", "first", "First", "second ", "second"]
        )

        self.assertEqual(
            [
                call.kwargs["score_by"][0]["query"]
                for call in self.index.documents.search.await_args_list
            ],
            ["first", "First", "second"],
        )
        self.assertEqual(
            [document["id"] for document in result], ["first", "First", "second"]
        )

    async def test_limits_in_flight_searches_to_four(self):
        four_started = asyncio.Event()
        release_searches = asyncio.Event()
        started = 0

        async def search(**_kwargs):
            nonlocal started
            started += 1
            if started == 4:
                four_started.set()
            await release_searches.wait()
            return SimpleNamespace(matches=[])

        self.index.documents.search.side_effect = search
        task = asyncio.create_task(
            self.integration.retrieve_documents(["1", "2", "3", "4", "5"])
        )
        try:
            await asyncio.wait_for(four_started.wait(), timeout=3)
            self.assertEqual(self.index.documents.search.await_count, 4)
        finally:
            release_searches.set()
            await asyncio.wait_for(task, timeout=3)
        self.assertEqual(self.index.documents.search.await_count, 5)

    async def test_failure_cancels_pending_search_before_closing_index(self):
        slow_started = asyncio.Event()
        slow_cancelled = asyncio.Event()

        async def search(**kwargs):
            if kwargs["score_by"][0]["query"] == "bad":
                await slow_started.wait()
                raise RuntimeError("search failed")
            slow_started.set()
            try:
                await asyncio.Event().wait()
            finally:
                slow_cancelled.set()

        async def close_index(*_args):
            self.assertTrue(slow_cancelled.is_set())

        self.index.documents.search.side_effect = search
        self.index.__aexit__.side_effect = close_index
        with self.assertRaisesRegex(RuntimeError, "search failed"):
            await self.integration.retrieve_documents(["slow", "bad"])
        self.client.__aexit__.assert_awaited_once()

    async def test_cancellation_cleans_up_pending_searches(self):
        started = asyncio.Event()
        cancelled = asyncio.Event()

        async def search(**_kwargs):
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()

        self.index.documents.search.side_effect = search
        task = asyncio.create_task(self.integration.retrieve_documents(["slow"]))
        await asyncio.wait_for(started.wait(), timeout=3)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertTrue(cancelled.is_set())
        self.index.__aexit__.assert_awaited_once()
        self.client.__aexit__.assert_awaited_once()

    async def test_module_level_wrapper_awaits_retrieval(self):
        self.index.documents.search.return_value = SimpleNamespace(matches=[])
        with patch(
            "Generation.integrations.pinecone.get_pinecone_integration",
            return_value=self.integration,
        ) as get_integration:
            result = await retrieve_documents(["query"])

        self.assertEqual(result, [])
        get_integration.assert_called_once()
        self.index.documents.search.assert_awaited_once()

    async def test_single_empty_and_invalid_queries(self):
        self.index.documents.search.return_value = SimpleNamespace(
            matches=[_match("one", 0.7, "content")]
        )
        self.assertEqual(await self.integration.retrieve_documents([]), [])
        with self.assertRaisesRegex(ValueError, "non-empty strings"):
            await self.integration.retrieve_documents([" "])
        self.client_factory.assert_not_called()
        result = await self.integration.retrieve_documents(["one"])
        self.assertEqual([document["id"] for document in result], ["one"])
        self.index.documents.search.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
