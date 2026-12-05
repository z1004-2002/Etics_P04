from pathlib import Path

import pytest

from etics.application.dto import TrainingSample
from etics.application.errors import ConfigurationError
from etics.domain.entities import Clause
from etics.domain.value_objects import LabelDataset
from etics.infrastructure.ml.embeddings_classifier import EmbeddingsDocumentClassifier
from tests.fakes.fakes import FakeEmbedder

TOXIC_TEXTS = ("astreinte permanente sans compensation", "non-concurrence illimitée sans indemnité")
HEALTHY_TEXTS = ("horaires hebdomadaires réguliers", "congés payés selon la convention")


def samples(per_class: int) -> list[TrainingSample]:
    result: list[TrainingSample] = []
    for i in range(per_class):
        for label, texts in (
            (LabelDataset.TOXIC, TOXIC_TEXTS),
            (LabelDataset.NON_TOXIC, HEALTHY_TEXTS),
        ):
            clauses = tuple(Clause(n, f"{text} variante {i}") for n, text in enumerate(texts))
            result.append(TrainingSample(len(result), None, label, clauses))
    return result


def classifier(path: Path, cv_folds: int = 3) -> EmbeddingsDocumentClassifier:
    return EmbeddingsDocumentClassifier(
        embedder=FakeEmbedder(),
        model_path=path,
        threshold=0.5,
        seed=42,
        regularization=1.0,
        cv_folds=cv_folds,
    )


def test_trained_model_scores_toxic_documents_above_healthy_ones(tmp_path: Path) -> None:
    model = classifier(tmp_path / "m.joblib")
    model.train(samples(per_class=10))

    toxic = model.classify([Clause(1, "astreinte permanente sans compensation")])
    healthy = model.classify([Clause(1, "horaires hebdomadaires réguliers")])

    assert toxic.score > healthy.score
    assert toxic.is_toxic is True
    assert healthy.is_toxic is False


def test_report_gives_document_level_cross_validation(tmp_path: Path) -> None:
    report = classifier(tmp_path / "m.joblib").train(samples(per_class=10))

    assert (report.nb_documents, report.nb_toxic, report.cv_folds) == (20, 10, 3)
    assert report.cv_accuracy is not None
    assert 0.0 <= report.cv_accuracy <= 1.0


def test_small_corpus_reduces_or_skips_cross_validation(tmp_path: Path) -> None:
    report = classifier(tmp_path / "m.joblib", cv_folds=5).train(samples(per_class=2))

    assert report.cv_folds == 2


def test_single_document_per_class_skips_cross_validation(tmp_path: Path) -> None:
    report = classifier(tmp_path / "m.joblib").train(samples(per_class=1))

    assert (report.cv_folds, report.cv_accuracy) == (0, None)


def test_model_is_saved_and_reloaded_by_a_new_instance(tmp_path: Path) -> None:
    path = tmp_path / "models" / "m.joblib"
    classifier(path).train(samples(per_class=10))
    clauses = [Clause(1, "astreinte permanente sans compensation")]

    reloaded = classifier(path).classify(clauses)

    assert reloaded.is_toxic is True


def test_classifying_without_a_trained_model_explains_what_to_do(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError, match="train-classifier"):
        classifier(tmp_path / "absent.joblib").classify([Clause(1, "texte")])


def test_training_is_reproducible_with_the_same_seed(tmp_path: Path) -> None:
    first = classifier(tmp_path / "a.joblib").train(samples(per_class=10))
    second = classifier(tmp_path / "b.joblib").train(samples(per_class=10))

    assert (first.cv_accuracy, first.cv_f1_toxic) == (second.cv_accuracy, second.cv_f1_toxic)
