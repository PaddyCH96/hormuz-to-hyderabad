"""Unit tests for RagService."""
import sys
from unittest.mock import MagicMock, patch

# Mock chromadb before importing knowledge_base / rag_service
_mock_chromadb = MagicMock()
sys.modules["chromadb"] = _mock_chromadb
sys.modules["chromadb.utils"] = MagicMock()
sys.modules["chromadb.utils.embedding_functions"] = MagicMock()

from app.models.analyst import Conversation
from app.services.rag_service import RagService


class TestRagServiceFAQFallback:
    """Tests for FAQ fallback when LLM is unavailable."""

    def test_faq_fallback_keyword_match(self):
        svc = RagService()
        answer, citations = svc._faq_fallback("How are scenario forecasts calculated?")
        assert "deterministic heuristic model" in answer
        assert any("FAQ" in c for c in citations)

    def test_faq_fallback_no_match(self):
        svc = RagService()
        answer, citations = svc._faq_fallback("xyz completely unrelated query")
        assert "unavailable right now" in answer
        assert citations == []

    def test_faq_fallback_empty(self):
        svc = RagService()
        answer, citations = svc._faq_fallback("")
        assert "unavailable right now" in answer


class TestRagServiceAnswer:
    """Tests for the main answer() method."""

    @patch.object(RagService, "_is_llm_available", return_value=False)
    def test_answer_falls_back_to_faq(self, mock_available):
        svc = RagService()
        conv = Conversation()
        answer, citations = svc.answer("What are the time horizons?", conversation=conv)

        assert "30 Days" in answer
        assert len(citations) > 0
        assert len(conv.messages) == 2  # user + assistant
        assert conv.messages[0].role == "user"
        assert conv.messages[1].role == "assistant"

    @patch.object(RagService, "_is_llm_available", return_value=True)
    @patch.object(RagService, "_call_ollama", return_value=("Oil risk is high.", ["doc:scenario"]))
    def test_answer_with_llm(self, mock_ollama, mock_available):
        svc = RagService()
        conv = Conversation()
        answer, citations = svc.answer("What is the oil risk?", conversation=conv)

        assert answer == "Oil risk is high."
        assert citations == ["doc:scenario"]
        assert len(conv.messages) == 2

    @patch.object(RagService, "_is_llm_available", return_value=True)
    @patch.object(RagService, "_call_ollama", return_value=("", []))
    @patch.object(RagService, "_call_cloud", return_value=("Cloud says yes.", ["cloud:doc"]))
    def test_answer_cloud_fallback(self, mock_cloud, mock_ollama, mock_available):
        svc = RagService()
        conv = Conversation()
        answer, citations = svc.answer("question", conversation=conv)

        assert answer == "Cloud says yes."
        assert citations == ["cloud:doc"]

    @patch.object(RagService, "_is_llm_available", return_value=True)
    @patch.object(RagService, "_call_ollama", return_value=("", []))
    @patch.object(RagService, "_call_cloud", return_value=("", []))
    def test_answer_all_llms_fail_falls_back_to_faq(self, mock_cloud, mock_ollama, mock_available):
        svc = RagService()
        conv = Conversation()
        answer, citations = svc.answer("forecast", conversation=conv)

        assert "unavailable right now" not in answer  # keyword match should find something
        assert len(conv.messages) == 2


class TestRagServiceParseAnswer:
    def test_extracts_citations(self):
        svc = RagService()
        text = "The risk is high. [source: ScenarioEngine] Also see [source: FAQ]."
        clean, citations = svc._parse_answer(text)
        assert clean == "The risk is high. Also see ."
        assert citations == ["ScenarioEngine", "FAQ"]

    def test_no_citations(self):
        svc = RagService()
        clean, citations = svc._parse_answer("Just text.")
        assert clean == "Just text."
        assert citations == []


class TestRagServiceFormatContext:
    def test_empty_chunks(self):
        svc = RagService()
        result = svc._format_context([])
        assert "No relevant documents" in result

    def test_with_chunks(self):
        svc = RagService()
        chunks = [
            {"content": "Oil price surge", "source": "doc:report"},
            {"content": "INR depreciation", "source": "doc:macro"},
        ]
        result = svc._format_context(chunks)
        assert "Oil price surge" in result
        assert "INR depreciation" in result


class TestRagServiceFormatHistory:
    def test_empty_conversation(self):
        svc = RagService()
        conv = Conversation()
        result = svc._format_history(conv)
        assert result == ""

    def test_with_messages(self):
        svc = RagService()
        conv = Conversation()
        conv.add_user("Hello")
        conv.add_assistant("Hi there", [])
        result = svc._format_history(conv)
        assert "USER: Hello" in result
        assert "ASSISTANT: Hi there" in result

    def test_respects_max_history(self):
        svc = RagService()
        conv = Conversation()
        for i in range(20):
            conv.add_user(f"Q{i}")
            conv.add_assistant(f"A{i}", [])
        result = svc._format_history(conv)
        # Should only include last MAX_HISTORY_MESSAGES (12)
        lines = [l for l in result.split("\n") if l]
        assert len(lines) <= 12


class TestRagServiceLLMAvailability:
    @patch("app.services.rag_service.requests.get")
    def test_ollama_available(self, mock_get):
        mock_get.return_value = MagicMock(status_code=200)
        svc = RagService()
        assert svc._is_llm_available() is True

    @patch("app.services.rag_service.requests.get")
    def test_ollama_unavailable(self, mock_get):
        mock_get.side_effect = Exception("Connection refused")
        svc = RagService()
        assert svc._is_llm_available() is False

    def test_cached_availability(self):
        svc = RagService()
        svc._ollama_available = True
        assert svc._is_llm_available() is True


class TestRagServiceExport:
    def test_export_markdown(self):
        conv = Conversation()
        conv.add_user("What is the risk?")
        conv.add_assistant("High risk.", ["FAQ: test"])
        md = RagService.export_conversation_markdown(conv)
        assert "Analyst Chat" in md
        assert "**USER**: What is the risk?" in md
        assert "**ASSISTANT**: High risk." in md
