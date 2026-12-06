"""Totaux de jetons consommés (M15) ; lus depuis le journal par l'infrastructure."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TokenTotals:
    """Agrégat par modèle ; ne distingue pas les méthodes (non journalisé)."""

    calls: int
    prompt_tokens: int
    completion_tokens: int
