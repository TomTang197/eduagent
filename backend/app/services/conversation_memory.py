from __future__ import annotations

from collections import defaultdict, deque


class ConversationMemory:
    def __init__(self, window_size: int = 10) -> None:
        self._window_size = window_size
        self._messages: dict[str, deque[str]] = defaultdict(lambda: deque(maxlen=self._window_size))

    def append(self, conversation_id: str, role: str, content: str) -> None:
        self._messages[conversation_id].append(f"{role}: {content}")

    def summarize(self, conversation_id: str) -> str:
        messages = list(self._messages[conversation_id])
        if not messages:
            return f"{conversation_id}: no conversation history"
        return f"{conversation_id}: " + " | ".join(messages)
