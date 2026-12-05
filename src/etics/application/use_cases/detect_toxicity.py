"""Détection de toxicité sur le split demandé."""

from etics.application.ports.repositories import ToxicityRepository
from etics.application.ports.toxicity_detector import ToxicityDetector
from etics.domain.value_objects import Split


class DetectToxicity:
    """Détection de toxicité sur le split demandé."""

    def __init__(self, *, detector: ToxicityDetector, repository: ToxicityRepository) -> None:
        self._detector = detector
        self._repository = repository

    def execute(self, split: Split) -> int:
        raise NotImplementedError("TODO(M8)")
