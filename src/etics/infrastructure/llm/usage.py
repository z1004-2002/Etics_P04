"""Compteurs d'usage d'un run et journal des jetons."""

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from etics.application.token_usage import TokenTotals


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


def summarize_token_log(path: Path) -> dict[str, TokenTotals]:
    """Lit `token_usage.jsonl` et agrège par modèle ; `{}` si le journal n'existe pas encore."""
    if not path.exists():
        return {}
    totals: dict[str, TokenTotals] = {}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            entry = json.loads(line)
            model = entry["model"]
            current = totals.get(model, TokenTotals(0, 0, 0))
            totals[model] = TokenTotals(
                current.calls + 1,
                current.prompt_tokens + entry["prompt_tokens"],
                current.completion_tokens + entry["completion_tokens"],
            )
    return totals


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
