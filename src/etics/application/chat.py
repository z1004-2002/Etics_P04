"""Chatbot ancré (M19) : réponse structurée et vérification des citations par le code."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

_KINDS = ("clause", "article", "field")

DISCLAIMER = "Information, pas un avis juridique."
UNRELIABLE_ANSWER = "Je ne peux pas répondre de façon fiable : aucune source pertinente trouvée."


@dataclass(frozen=True)
class ContextChunk:
    """Élément fourni au LLM ; une citation doit désigner un `(kind, id)` présent ici."""

    kind: str
    id: str
    text: str


@dataclass(frozen=True)
class ChatCitation:
    kind: str
    id: str


@dataclass(frozen=True)
class ChatAnswer:
    answerable: bool
    answer: str
    citations: tuple[ChatCitation, ...] = ()


@dataclass(frozen=True)
class ChatPlan:
    """Simulation (`--dry-run`) : ce qu'une question coûterait, sans appeler le LLM."""

    model_id: str
    nb_calls: int
    nb_cached: int
    estimated_prompt_tokens: int


def chat_json_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {
            "answerable": {"type": "boolean"},
            "answer": {"type": "string"},
            "citations": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "kind": {"type": "string", "enum": list(_KINDS)},
                        "id": {"type": "string"},
                    },
                    "required": ["kind", "id"],
                },
            },
        },
        "required": ["answerable", "answer", "citations"],
    }


def parse_answer(raw: dict[str, Any], context: Sequence[ContextChunk]) -> ChatAnswer | None:
    """`None` si la structure est invalide, ou si une citation désigne un élément absent."""
    try:
        answerable = raw["answerable"]
        answer = raw["answer"]
        citations_raw = raw["citations"]
    except KeyError:
        return None
    if not isinstance(answerable, bool) or not isinstance(answer, str) or not answer.strip():
        return None
    if not isinstance(citations_raw, list):
        return None
    available = {(chunk.kind, chunk.id) for chunk in context}
    citations = _parse_citations(citations_raw, available)
    if citations is None:
        return None
    return ChatAnswer(answerable, answer.strip(), citations)


def _parse_citations(
    items: list[Any], available: set[tuple[str, str]]
) -> tuple[ChatCitation, ...] | None:
    citations: list[ChatCitation] = []
    for item in items:
        if not isinstance(item, dict):
            return None
        kind, item_id = item.get("kind"), item.get("id")
        if not isinstance(kind, str) or not isinstance(item_id, str):
            return None
        if (kind, item_id) not in available:
            return None
        citations.append(ChatCitation(kind, item_id))
    return tuple(citations)
