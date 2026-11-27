from collections import deque


class SessionMemory:
    """Stores recent user commands and Atlas replies for multi-turn context."""

    def __init__(self, max_turns: int = 8) -> None:
        self._turns: deque[tuple[str, str]] = deque(maxlen=max_turns)

    def add_turn(self, user_input: str, assistant_reply: str) -> None:
        self._turns.append((user_input.strip(), assistant_reply.strip()))

    def format_context(self) -> str:
        if not self._turns:
            return ""
        lines = [f"User: {u}\nAtlas: {a}" for u, a in self._turns]
        return "RECENT CONVERSATION CONTEXT:\n" + "\n---\n".join(lines)

    def clear(self) -> None:
        self._turns.clear()
