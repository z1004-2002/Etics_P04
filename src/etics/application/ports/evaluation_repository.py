"""Ports de lecture pour l'évaluation et de chargement de l'entrepôt."""

from typing import Protocol

from etics.application.evaluation import (
    ClauseFlagStat,
    ScoredDocument,
    SplitMembership,
    WarehouseReport,
)
from etics.domain.value_objects import Split


class EvaluationRepository(Protocol):
    def memberships(self) -> list[SplitMembership]:
        """Documents étiquetés et répartis (tous splits)."""
        ...

    def scores(self, split: Split) -> list[ScoredDocument]:
        """Un score par document et par méthode, seulement si toutes ses clauses sont évaluées."""
        ...

    def clause_flag_stats(self, split: Split) -> list[ClauseFlagStat]: ...


class WarehouseLoader(Protocol):
    def load(self) -> WarehouseReport:
        """Recharge entièrement l'entrepôt depuis la base opérationnelle (idempotent)."""
        ...
