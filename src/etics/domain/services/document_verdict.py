"""Verdict d'un document à partir des niveaux de ses clauses."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from etics.domain.value_objects import ToxicityLevel


@dataclass(frozen=True)
class DocumentVerdict:
    level: ToxicityLevel
    is_toxic: bool


class DocumentVerdictPolicy(Protocol):
    """Stratégie interchangeable de verdict de document."""

    def decide(self, clause_levels: Sequence[ToxicityLevel]) -> DocumentVerdict: ...


@dataclass(frozen=True)
class MaxLevelPolicy:
    """Niveau du document = maximum des clauses ; toxique si ce maximum atteint le seuil.

    Le seuil est un paramètre (choisi sur `dev`, jamais sur `test`).
    """

    threshold: int

    def decide(self, clause_levels: Sequence[ToxicityLevel]) -> DocumentVerdict:
        level = max(clause_levels, default=ToxicityLevel(0))
        return DocumentVerdict(level=level, is_toxic=level.value >= self.threshold)
