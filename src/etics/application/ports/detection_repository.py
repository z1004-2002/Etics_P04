"""Ports de lecture et d'écriture pour le découpage, l'entraînement et la détection."""

from collections.abc import Mapping, Sequence
from typing import Protocol

from etics.application.dto import DetectionDocument, TrainingReport, TrainingSample
from etics.domain.services.splitting import SplitItem
from etics.domain.value_objects import Split


class SplitRepository(Protocol):
    def list_labeled(self) -> list[SplitItem]:
        """Documents portant une étiquette de dossier."""
        ...

    def count_unlabeled(self) -> int: ...

    def assign(self, assignment: Mapping[int, Split]) -> None: ...


class DetectionRepository(Protocol):
    def documents_in_split(self, split: Split) -> list[DetectionDocument]: ...

    def training_samples(self) -> list[TrainingSample]:
        """Documents du seul split `train` (jamais `dev` ni `test`)."""
        ...

    def clause_texts_outside_train(self) -> list[str]:
        """Textes des clauses des documents `dev` et `test`, pour détecter une fuite few-shot."""
        ...


class DocumentClassifierTrainer(Protocol):
    def train(self, samples: Sequence[TrainingSample]) -> TrainingReport: ...
