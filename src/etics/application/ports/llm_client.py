"""Port du client LLM."""

from collections.abc import Sequence
from typing import Any, Protocol

from etics.application.dto import ChatMessage


class LLMClient(Protocol):
    model_id: str

    def generate_structured(
        self, messages: Sequence[ChatMessage], schema: dict[str, Any]
    ) -> dict[str, Any]:
        """Réponse JSON conforme à `schema` (temperature=0)."""
        ...

    def is_cached(self, messages: Sequence[ChatMessage], schema: dict[str, Any]) -> bool:
        """Vrai si la réponse est déjà en cache (aucun appel ne serait fait)."""
        ...
