from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ChatMessage:
    role: str
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    citations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp.isoformat(),
            "citations": self.citations,
        }


@dataclass
class Conversation:
    messages: list[ChatMessage] = field(default_factory=list)
    page_context: str | None = None
    scenario_context: str | None = None
    created_at: datetime = field(default_factory=datetime.now)

    def add_user(self, content: str) -> None:
        self.messages.append(ChatMessage(role="user", content=content))

    def add_assistant(self, content: str, citations: list[str] | None = None) -> None:
        self.messages.append(
            ChatMessage(role="assistant", content=content, citations=citations or [])
        )

    def get_history(self, max_messages: int = 12) -> list[ChatMessage]:
        return self.messages[-max_messages:]

    def clear(self) -> None:
        self.messages.clear()
        self.page_context = None
        self.scenario_context = None

    def to_markdown(self) -> str:
        lines = [f"# Analyst Chat — {self.created_at.strftime('%Y-%m-%d %H:%M')}\n"]
        for msg in self.messages:
            lines.append(f"**{msg.role.upper()}**: {msg.content}")
            if msg.citations:
                lines.append(f"  - Sources: {', '.join(msg.citations)}")
        return "\n\n".join(lines)


@dataclass
class FAQEntry:
    question: str
    answer: str
    category: str
    tags: list[str]

    def matches(self, query: str) -> bool:
        q = query.lower()
        return (
            q in self.question.lower()
            or q in self.answer.lower()
            or any(t in q for t in self.tags)
        )


def build_default_conversation() -> Conversation:
    return Conversation()
