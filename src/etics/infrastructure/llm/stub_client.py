"""Client LLM hors ligne et déterministe, pour exécuter la chaîne sans Groq (démonstration).

Il ne produit PAS une vraie extraction : une clause par paragraphe « Article … » et aucun champ.
"""

import logging
import re
from collections.abc import Sequence
from typing import Any

from etics.application.dto import ChatMessage

logger = logging.getLogger(__name__)

_PARAGRAPH = re.compile(r"^\[(P\d+)\] (.*)$")
_ARTICLE = re.compile(r"^article\b", re.IGNORECASE)
TITLE_MAX_LENGTH = 80


class StubLLMClient:
    """Implémente `LLMClient` sans réseau ; à n'utiliser que pour tester le flux d'ingestion."""

    model_id = "stub"

    def __init__(self) -> None:
        logger.warning("LLM_BACKEND=stub : aucune extraction réelle, résultats non exploitables.")

    def is_cached(self, messages: Sequence[ChatMessage], schema: dict[str, Any]) -> bool:
        return False

    def generate_structured(
        self, messages: Sequence[ChatMessage], schema: dict[str, Any]
    ) -> dict[str, Any]:
        groups: list[list[tuple[str, str]]] = []
        for line in messages[-1].content.splitlines():
            match = _PARAGRAPH.match(line)
            if match is None:
                continue
            paragraph = (match.group(1), match.group(2))
            if _ARTICLE.match(paragraph[1]) or not groups:
                groups.append([paragraph])
            else:
                groups[-1].append(paragraph)
        clauses = [
            {
                "paragraph_ids": [pid for pid, _ in group],
                "clause_type": None,
                "title": group[0][1][:TITLE_MAX_LENGTH],
            }
            for group in groups
        ]
        return {"clauses": clauses, "fields": {}}
