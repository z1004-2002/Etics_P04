from etics.application.dataset import DatasetDocument
from etics.domain.value_objects import LabelDataset
from etics.infrastructure.ml.shortcut_baseline import SklearnShortcutBaseline


def corpus(*, leak: bool) -> list[DatasetDocument]:
    documents = []
    for i in range(40):
        toxic = i % 2 == 0
        label = LabelDataset.TOXIC if toxic else LabelDataset.NON_TOXIC
        origin = ("genere" if toxic else "reel") if leak else ("reel", "genere")[i // 2 % 2]
        documents.append(DatasetDocument(i, label, origin, "CDI", None, None, 5000 + i * 7 % 13))
    return documents


def test_origin_that_perfectly_separates_folders_is_detected_as_a_shortcut() -> None:
    score = SklearnShortcutBaseline(cv_folds=4).evaluate(corpus(leak=True), seed=1)

    assert score.accuracy is not None and score.accuracy > 0.9
    assert "origine" in score.features


def test_uninformative_metadata_stays_close_to_chance() -> None:
    score = SklearnShortcutBaseline(cv_folds=4).evaluate(corpus(leak=False), seed=1)

    assert score.accuracy is not None and score.accuracy < 0.75


def test_too_few_documents_per_class_gives_no_score() -> None:
    score = SklearnShortcutBaseline(cv_folds=5).evaluate(corpus(leak=True)[:2], seed=1)

    assert score.accuracy is None
