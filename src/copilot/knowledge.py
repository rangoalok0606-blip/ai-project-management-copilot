from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class KnowledgeItem:
    key: str
    text: str
    metadata: dict[str, str] = field(default_factory=dict)


class InMemoryVectorStore:
    """Lightweight semantic-ish lookup using token overlap as a placeholder."""

    def __init__(self) -> None:
        self._items: list[KnowledgeItem] = []

    def add(self, item: KnowledgeItem) -> None:
        self._items.append(item)

    def search(self, query: str, top_k: int = 5) -> list[KnowledgeItem]:
        q_tokens = set(query.lower().split())
        scored = []
        for item in self._items:
            overlap = len(q_tokens.intersection(item.text.lower().split()))
            if overlap:
                scored.append((overlap, item))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [item for _, item in scored[:top_k]]
