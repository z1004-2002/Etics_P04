"""Entraînement du classifieur de niveau 2 sur le seul split `train`."""

from etics.application.dto import TrainingReport
from etics.application.errors import NotFoundError
from etics.application.ports.detection_repository import (
    DetectionRepository,
    DocumentClassifierTrainer,
)
from etics.domain.value_objects import LabelDataset


class TrainDocumentClassifier:
    """L'étiquette d'entraînement est celle du dossier, au niveau du document."""

    def __init__(
        self, *, repository: DetectionRepository, trainer: DocumentClassifierTrainer
    ) -> None:
        self._repository = repository
        self._trainer = trainer

    def execute(self) -> TrainingReport:
        samples = self._repository.training_samples()
        present = {sample.label_dataset for sample in samples}
        if present != set(LabelDataset):
            raise NotFoundError(
                "Le split `train` doit contenir des documents des deux classes : "
                "lancer `etics dataset split`."
            )
        return self._trainer.train(samples)
