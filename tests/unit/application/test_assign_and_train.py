import pytest

from etics.application.dto import DetectionDocument
from etics.application.errors import NotFoundError
from etics.application.use_cases.assign_splits import AssignSplits
from etics.application.use_cases.train_document_classifier import TrainDocumentClassifier
from etics.domain.entities import Clause
from etics.domain.services.splitting import SplitItem, SplitRatios
from etics.domain.value_objects import LabelDataset, Split
from tests.fakes.fakes import (
    FakeClassifierTrainer,
    InMemoryDetectionRepository,
    InMemorySplitRepository,
)


def labeled(count: int) -> list[SplitItem]:
    items = [SplitItem(i, LabelDataset.TOXIC) for i in range(count)]
    return items + [SplitItem(1000 + i, LabelDataset.NON_TOXIC) for i in range(count)]


def test_assign_splits_stores_the_assignment_and_reports_counts_per_label() -> None:
    repository = InMemorySplitRepository(labeled(50), unlabeled=2)
    use_case = AssignSplits(repository=repository, ratios=SplitRatios(80, 10, 10))

    report = use_case.execute(seed=42)

    assert len(repository.assignment) == 100
    assert report.counts[Split.TRAIN][LabelDataset.TOXIC] == 40
    assert report.counts[Split.DEV][LabelDataset.NON_TOXIC] == 5
    assert report.unlabeled == 2


def test_assign_splits_without_labeled_documents_is_an_error() -> None:
    use_case = AssignSplits(repository=InMemorySplitRepository([]), ratios=SplitRatios(80, 10, 10))

    with pytest.raises(NotFoundError, match="ingest"):
        use_case.execute(seed=1)


def doc(document_id: int, label: LabelDataset) -> DetectionDocument:
    return DetectionDocument(document_id, f"{document_id}.pdf", label, (Clause(1, "texte"),))


def test_classifier_is_trained_without_any_dev_or_test_document() -> None:
    repository = InMemoryDetectionRepository(
        {
            Split.TRAIN: [doc(1, LabelDataset.TOXIC), doc(2, LabelDataset.NON_TOXIC)],
            Split.DEV: [doc(3, LabelDataset.TOXIC)],
            Split.TEST: [doc(4, LabelDataset.NON_TOXIC)],
        }
    )
    trainer = FakeClassifierTrainer()

    TrainDocumentClassifier(repository=repository, trainer=trainer).execute()

    assert sorted(sample.document_id for sample in trainer.samples) == [1, 2]


def test_training_needs_both_classes_in_train() -> None:
    repository = InMemoryDetectionRepository({Split.TRAIN: [doc(1, LabelDataset.TOXIC)]})

    with pytest.raises(NotFoundError, match="deux classes"):
        TrainDocumentClassifier(repository=repository, trainer=FakeClassifierTrainer()).execute()
