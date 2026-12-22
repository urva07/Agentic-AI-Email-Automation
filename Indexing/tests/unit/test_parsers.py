import unittest

from agentic_rag.pipeline.ingestion.parsers.base_parser import BaseParser


class BaseParserTests(unittest.TestCase):
    def test_base_parser_is_abstract(self):
        self.assertTrue(BaseParser.__abstractmethods__)
        with self.assertRaises(TypeError):
            BaseParser()
