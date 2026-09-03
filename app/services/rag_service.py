"""
RAG-powered Analyst Service — natural language query interface.

Falls back to pre-computed FAQ when no LLM is available.
Hybrid: Ollama local → cloud API (OpenAI/Anthropic).
"""

import requests

from app.models.analyst import Conversation, FAQEntry
from app.services.knowledge_base import KnowledgeBase
from config import faq as faq_config
from config.settings import CLOUD_API_KEY, CLOUD_API_PROVIDER, OLLAMA_ENDPOINT, OLLAMA_MODEL
from utils.logging import setup_logger

logger = setup_logger("rag_service")

SYSTEM_PROMPT = """You are a neutral, data-driven geopolitical and macroeconomic analyst.
You answer questions about the Hormuz Strait conflict (Feb 2026) and its impact on Indian markets.
Cite specific sources when making claims.
Be precise: include numbers, sector names, and time horizons when relevant.
If you don't know something, say so rather than guessing."""

MAX_HISTORY_MESSAGES = 12  # ~6 exchanges


class RagService:
    """
    Orchestrates: knowledge retrieval → LLM call → answer formatting.

    Consumer of: KnowledgeBase (ChromaDB search)
    Providers: Ollama local LLM or cloud API (OpenAI/Anthropic)
    Fallback: keyword-matched FAQ from config/faq.py
    """

    def __init__(self) -> None:
        self._kb = KnowledgeBase()
        self._ollama_available: bool | None = None  # cached check

    def answer(
        self,
        query: str,
        page_context: str | None = None,
        scenario_context: str | None = None,
        conversation: Conversation | None = None,
    ) -> tuple[str, list[str]]:
        """
        Process a user query and return (answer_text, citations).

        Flow:
        1. Ensure conversation exists (create if None)
        2. Check LLM availability (Ollama then cloud)
        3. If unavailable → FAQ fallback
        4. Retrieve relevant docs from ChromaDB
        5. Build prompt with system + context + history + query
        6. Call LLM, parse answer + citations
        7. Return
        """
        if conversation is None:
            conversation = Conversation()

        conversation.add_user(query)
        conversation.page_context = page_context
        conversation.scenario_context = scenario_context

        if not self._is_llm_available():
            answer, citations = self._faq_fallback(query)
            conversation.add_assistant(answer, citations)
            return answer, citations

        chunks = self._kb.search(query, n_results=5)
        context_text = self._format_context(chunks)

        history_text = self._format_history(conversation)
        system = SYSTEM_PROMPT
        prompt = (
            f"{system}\n\n# Context\n{context_text}\n\n"
            f"# Conversation\n{history_text}\n\n# Question\n{query}"
        )

        answer, raw_citations = self._call_ollama(prompt)
        if answer:
            conversation.add_assistant(answer, raw_citations)
            return answer, raw_citations

        answer, raw_citations = self._call_cloud(prompt)
        if answer:
            conversation.add_assistant(answer, raw_citations)
            return answer, raw_citations

        logger.warning("Both Ollama and cloud LLM failed — using FAQ fallback")
        answer, citations = self._faq_fallback(query)
        conversation.add_assistant(answer, citations)
        return answer, citations

    def _is_llm_available(self) -> bool:
        """Check if Ollama is running."""
        if self._ollama_available is not None:
            return self._ollama_available
        try:
            resp = requests.get(f"{OLLAMA_ENDPOINT}/api/tags", timeout=5)
            self._ollama_available = resp.status_code == 200
        except Exception:
            self._ollama_available = False
        return self._ollama_available

    def _call_ollama(self, prompt: str) -> tuple[str, list[str]]:
        """Call local Ollama. Returns (answer, citations). Empty answer on failure."""
        try:
            resp = requests.post(
                f"{OLLAMA_ENDPOINT}/api/generate",
                json={
                    "model": OLLAMA_MODEL,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.3, "num_predict": 800},
                },
                timeout=60,
            )
            if resp.status_code != 200:
                return "", []
            text = resp.json().get("response", "")
            return self._parse_answer(text)
        except Exception as e:
            logger.warning(f"Ollama call failed: {e}")
            return "", []

    def _call_cloud(self, prompt: str) -> tuple[str, list[str]]:
        """Call cloud API (OpenAI or Anthropic). Returns (answer, citations)."""
        if not CLOUD_API_KEY:
            return "", []
        try:
            if CLOUD_API_PROVIDER == "anthropic":
                return self._call_anthropic(prompt)
            return self._call_openai(prompt)
        except Exception as e:
            logger.warning(f"Cloud LLM call failed: {e}")
            return "", []

    def _call_openai(self, prompt: str) -> tuple[str, list[str]]:
        from openai import OpenAI

        client = OpenAI(api_key=CLOUD_API_KEY)
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=800,
        )
        text = resp.choices[0].message.content or ""
        return self._parse_answer(text)

    def _call_anthropic(self, prompt: str) -> tuple[str, list[str]]:
        from anthropic import Anthropic

        client = Anthropic(api_key=CLOUD_API_KEY)
        resp = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=800,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )
        text = resp.content[0].text
        return self._parse_answer(text)

    def _parse_answer(self, text: str) -> tuple[str, list[str]]:
        """Extract citations from answer text. Looks for [source: ...] markers."""
        import re

        citations = re.findall(r"\[source:\s*([^\]]+)\]", text)
        clean = re.sub(r"\[source:\s*[^\]]+\]\s*", "", text).strip()
        return clean, citations

    def _format_context(self, chunks: list[dict]) -> str:
        """Format retrieved chunks for prompt injection."""
        if not chunks:
            return "No relevant documents found in the knowledge base."
        parts = []
        for i, chunk in enumerate(chunks):
            parts.append(f"[Doc {i+1}] {chunk.get('source', 'unknown')}\n{chunk.get('content', '')}")
        return "\n\n".join(parts)

    def _format_history(self, conversation: Conversation) -> str:
        """Format last MAX_HISTORY_MESSAGES from conversation for prompt."""
        msgs = conversation.get_history(MAX_HISTORY_MESSAGES)
        if not msgs:
            return ""
        lines = []
        for m in msgs:
            lines.append(f"{m.role.upper()}: {m.content}")
        return "\n".join(lines)

    def _faq_fallback(self, query: str) -> tuple[str, list[str]]:
        """Keyword-match FAQ entries when LLM is unavailable."""
        entries = faq_config.FAQ_ENTRIES
        best: FAQEntry | None = None
        best_score = 0
        q_lower = query.lower()
        for e in entries:
            score = sum(1 for t in e.tags if t in q_lower)
            score += sum(
                1 for w in q_lower.split()
                if w in e.question.lower() or w in e.answer.lower()
            )
            if score > best_score:
                best_score = score
                best = e
        if best and best_score > 0:
            return best.answer, [f"FAQ: {best.question}"]
        return (
            "The Analyst is unavailable right now. Please try again when the LLM service is running, "
            "or explore the Sector Heatmap and Scenario Simulator pages for answers.",
            [],
        )

    @staticmethod
    def export_conversation_markdown(conversation: Conversation) -> str:
        return conversation.to_markdown()
