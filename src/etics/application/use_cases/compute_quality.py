"""Contrôles qualité d'un contrat extrait."""

from etics.application.dto import IngestedDocument
from etics.application.ports.repositories import QualityCheckRepository
from etics.domain.entities import QualityCheck


class ComputeQuality:
    """Contrôles qualité d'un contrat extrait."""

    def __init__(self, *, checks: QualityCheckRepository) -> None:
        self._checks = checks

    def execute(self, ingested: IngestedDocument) -> tuple[QualityCheck, ...]:
        raise NotImplementedError("TODO(M6)")
