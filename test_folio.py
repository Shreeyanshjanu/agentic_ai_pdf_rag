"""Offline checks: python -m unittest -v"""

import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from langchain_core.language_models.fake_chat_models import FakeListChatModel

from agent import NOT_FOUND, ask
from document import DocumentError, PdfIndex, extract, preview
from provider import ConfigurationError, get_model

SAMPLE = Path(__file__).parent / "assets" / "Hackathon-guide.pdf"


def reply(page=1, quote="Entry is free."):
    return json.dumps(
        {"answer": "No entry fee.", "sources": [{"page": page, "quote": quote}]}
    )


class AgentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pdf = PdfIndex.build(SAMPLE.name, SAMPLE.read_bytes())

    def test_extract_search_and_render(self):
        self.assertEqual(self.pdf.page_count, 2)
        self.assertEqual(self.pdf.search("voucher")[0].metadata["page"], 2)
        self.assertEqual(self.pdf.search("page 1")[0].metadata["page"], 1)
        self.assertGreater(preview(self.pdf.data, 2).width, 0)

    def test_broken_pdf(self):
        for data in (b"", b"%PDF-1.7 corrupt"):
            with self.assertRaises(DocumentError):
                extract(data)

    def test_accepted_quote(self):
        model = FakeListChatModel(responses=[reply()])
        result = ask(self.pdf, "Is there an entry fee?", [], model)
        self.assertEqual(result.answer, "No entry fee.")
        self.assertFalse(result.retried)

    def test_rewrite_then_answer(self):
        model = FakeListChatModel(responses=['{"search":"entry fee"}', reply()])
        with patch.object(self.pdf, "search", wraps=self.pdf.search) as search:
            result = ask(self.pdf, "How much?", [], model)
            self.assertEqual(search.call_count, 2)
            search.assert_called_with("entry fee")
        self.assertTrue(result.retried)
        self.assertEqual(result.sources[0].page, 1)

    def test_reject_wrong_page_and_fabricated_quote(self):
        model = FakeListChatModel(
            responses=[reply(page=2), reply(quote="Made up."), reply()]
        )
        result = ask(self.pdf, "What does it cost?", [], model)
        self.assertEqual(result.answer, NOT_FOUND)
        self.assertEqual(result.sources, [])
        self.assertEqual(model.i, 2)

    def test_no_evidence(self):
        model = FakeListChatModel(responses=['{"search":"weather"}', "{}"])
        self.assertEqual(ask(self.pdf, "Will it rain?", [], model).answer, NOT_FOUND)


class ProviderTests(unittest.TestCase):
    def setUp(self):
        get_model.cache_clear()
        self.addCleanup(get_model.cache_clear)

    @patch.dict(os.environ, {}, clear=True)
    def test_missing_key(self):
        with self.assertRaises(ConfigurationError):
            get_model()

    @patch.dict(os.environ, {"XAI_API_KEY": "test-only"}, clear=True)
    def test_grok_default(self):
        model = get_model()
        self.assertEqual(model.openai_api_base, "https://api.x.ai/v1")
        self.assertTrue(model.use_responses_api)

    @patch.dict(
        os.environ,
        {
            "LLM_BASE_URL": "https://example.org/v1",
            "LLM_MODEL": "demo",
            "XAI_API_KEY": "test-only",
        },
        clear=True,
    )
    def test_other_provider_requires_separate_key(self):
        with self.assertRaises(ConfigurationError):
            get_model()
        os.environ["LLM_API_KEY"] = "test-only"
        self.assertFalse(get_model().use_responses_api)


if __name__ == "__main__":
    unittest.main()
