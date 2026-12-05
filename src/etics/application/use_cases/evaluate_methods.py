"""Évaluation au niveau document."""

from etics.application.ports.repositories import ToxicityRepository
from etics.domain.value_objects import Split


class EvaluateMethods:
    """Évaluation au niveau document."""

    def __init__(self, *, repository: ToxicityRepository) -> None:
        self._repository = repository

    def execute(self, split: Split) -> dict[str, float]:
        raise NotImplementedError("TODO(M9)")
