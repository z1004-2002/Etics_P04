"""Correction humaine d'une clause (`source = annotation`)."""

from etics.application.ports.repositories import ToxicityRepository
from etics.domain.entities import ToxicityAssessment


class ReviewClause:
    """Correction humaine d'une clause (`source = annotation`)."""

    def __init__(self, *, repository: ToxicityRepository) -> None:
        self._repository = repository

    def execute(self, assessment: ToxicityAssessment) -> None:
        raise NotImplementedError("TODO(M10)")
