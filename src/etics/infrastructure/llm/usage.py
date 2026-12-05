"""Compteurs d'usage d'un run et journal des jetons."""

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path


@dataclass
class LLMUsageTracker:
    """Compte les appels réels et les jetons consommés pendant un run (état explicite)."""

    max_calls: int
    token_budget: int
    calls: int = 0
    tokens: int = 0
    cache_hits: int = 0

    def exhausted_reason(self) -> str | None:
        if self.calls >= self.max_calls:
            return f"plafond d'appels atteint ({self.calls}/{self.max_calls})"
        if self.tokens >= self.token_budget:
            return f"budget de jetons atteint ({self.tokens}/{self.token_budget})"
        return None


class TokenLog:
    """Journal JSON lines des jetons ; ne contient aucun texte de contrat."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def append(self, model_id: str, prompt_tokens: int, completion_tokens: int) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "date": datetime.now(UTC).isoformat(),
            "model": model_id,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
        }
        with self._path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry) + "\n")
