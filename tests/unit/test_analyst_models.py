"""Unit tests for analyst data models."""
from datetime import datetime

from app.models.analyst import ChatMessage, Conversation, FAQEntry


class TestChatMessage:
    def test_basic_creation(self):
        msg = ChatMessage(role="user", content="Hello")
        assert msg.role == "user"
        assert msg.content == "Hello"
        assert isinstance(msg.timestamp, datetime)
        assert msg.citations == []

    def test_with_citations(self):
        msg = ChatMessage(role="assistant", content="Answer", citations=["doc:1", "doc:2"])
        assert msg.citations == ["doc:1", "doc:2"]

    def test_to_dict(self):
        msg = ChatMessage(role="user", content="Hello", citations=[])
        d = msg.to_dict()
        assert d["role"] == "user"
        assert d["content"] == "Hello"
        assert "timestamp" in d
        assert d["citations"] == []


class TestConversation:
    def test_empty_conversation(self):
        conv = Conversation()
        assert conv.messages == []
        assert conv.page_context is None
        assert conv.scenario_context is None
        assert isinstance(conv.created_at, datetime)

    def test_add_user(self):
        conv = Conversation()
        conv.add_user("What is the risk?")
        assert len(conv.messages) == 1
        assert conv.messages[0].role == "user"
        assert conv.messages[0].content == "What is the risk?"

    def test_add_assistant(self):
        conv = Conversation()
        conv.add_assistant("High risk.", ["source:1"])
        assert len(conv.messages) == 1
        assert conv.messages[0].role == "assistant"
        assert conv.messages[0].citations == ["source:1"]

    def test_add_assistant_no_citations(self):
        conv = Conversation()
        conv.add_assistant("No sources")
        assert conv.messages[0].citations == []

    def test_get_history(self):
        conv = Conversation()
        for i in range(5):
            conv.add_user(f"Q{i}")
            conv.add_assistant(f"A{i}")
        history = conv.get_history(max_messages=4)
        assert len(history) == 4
        assert history[-1].content == "A4"

    def test_clear(self):
        conv = Conversation()
        conv.add_user("Hello")
        conv.page_context = "Crisis Overview"
        conv.scenario_context = "Escalation"
        conv.clear()
        assert conv.messages == []
        assert conv.page_context is None
        assert conv.scenario_context is None

    def test_to_markdown(self):
        conv = Conversation()
        conv.add_user("What is the risk?")
        conv.add_assistant("High.", ["FAQ: test"])
        md = conv.to_markdown()
        assert "Analyst Chat" in md
        assert "**USER**: What is the risk?" in md
        assert "**ASSISTANT**: High." in md
        assert "Sources: FAQ: test" in md

    def test_to_markdown_no_citations(self):
        conv = Conversation()
        conv.add_user("Hello")
        conv.add_assistant("Hi")
        md = conv.to_markdown()
        assert "Sources:" not in md


class TestFAQEntry:
    def test_basic_creation(self):
        e = FAQEntry(
            question="How?",
            answer="Like this.",
            category="methodology",
            tags=["how", "method"],
        )
        assert e.question == "How?"
        assert e.answer == "Like this."

    def test_matches_question(self):
        e = FAQEntry(question="How are forecasts calculated?", answer="...", category="x", tags=[])
        assert e.matches("how are forecasts") is True

    def test_matches_answer(self):
        e = FAQEntry(question="Q", answer="Forecasts use deterministic models.", category="x", tags=[])
        assert e.matches("deterministic models") is True

    def test_matches_tag(self):
        e = FAQEntry(question="Q", answer="A", category="x", tags=["forecast", "model"])
        assert e.matches("forecast") is True

    def test_no_match(self):
        e = FAQEntry(question="Q", answer="A", category="x", tags=[])
        assert e.matches("xyz nonsense") is False
