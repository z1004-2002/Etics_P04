import pytest

from etics.application.dataset import DatasetDocument, DocumentText, ShortcutScore
from etics.application.errors import DatasetBlockedError, NotFoundError
from etics.application.use_cases.assign_splits import AssignSplits
from etics.application.use_cases.dataset_quality import (
    AnalyzeDataset,
    CheckShortcuts,
    GroupNearDuplicates,
)
from etics.domain.services.splitting import SplitItem, SplitRatios
from etics.domain.value_objects import LabelDataset
from tests.fakes.fakes import (
    FakeShortcutBaseline,
    InMemoryDatasetRepository,
    InMemorySplitRepository,
)

TOXIC, CLEAN = LabelDataset.TOXIC, LabelDataset.NON_TOXIC
CONTRACT = "le salarié est engagé en qualité de technicien pour une durée indéterminée " * 3


def doc(
    doc_id: int, label: LabelDataset | None, origin: str | None = None, group: str | None = None
) -> DatasetDocument:
    return DatasetDocument(doc_id, label, origin, "CDI", group, None, 1000 + doc_id)


def test_report_counts_documents_per_label_origin_and_contract_type() -> None:
    repository = InMemoryDatasetRepository(
        [doc(1, TOXIC, "reel"), doc(2, TOXIC, "genere"), doc(3, CLEAN, "genere"), doc(4, CLEAN)]
    )

    report = AnalyzeDataset(repository=repository).execute()

    assert report.by_label == {"toxique": 2, "non_toxique": 2}
    assert report.by_origin["genere"] == {"toxique": 1, "non_toxique": 1}
    assert report.by_origin["inconnu"] == {"non_toxique": 1}
    assert report.by_contract_type["CDI"] == {"toxique": 2, "non_toxique": 2}
    assert report.mixed_groups == {}


def test_report_flags_a_group_present_in_both_folders() -> None:
    repository = InMemoryDatasetRepository([doc(1, TOXIC, group="g1"), doc(2, CLEAN, group="g1")])

    report = AnalyzeDataset(repository=repository).execute()

    assert report.mixed_groups == {"g1": (1, 2)}


def test_report_on_an_empty_database_is_an_error() -> None:
    with pytest.raises(NotFoundError):
        AnalyzeDataset(repository=InMemoryDatasetRepository()).execute()


def dedupe(texts: list[DocumentText]) -> tuple[InMemoryDatasetRepository, GroupNearDuplicates]:
    repository = InMemoryDatasetRepository(texts=texts)
    return repository, GroupNearDuplicates(repository=repository, threshold=0.8, ngram=3)


def test_near_duplicate_placed_in_the_other_folder_is_detected_and_blocking() -> None:
    texts = [
        DocumentText(1, TOXIC, CONTRACT),
        DocumentText(2, CLEAN, CONTRACT + " ajout"),
        DocumentText(3, CLEAN, "un tout autre document sans aucun rapport avec les autres"),
    ]
    repository, use_case = dedupe(texts)

    report = use_case.execute()

    assert report.groups == ((1, 2),)
    assert report.mixed_groups == {"g1": (1, 2)}
    assert repository.groups == {1: "g1", 2: "g1", 3: None}


def test_near_duplicates_in_the_same_folder_are_grouped_without_alert() -> None:
    texts = [DocumentText(1, TOXIC, CONTRACT), DocumentText(2, TOXIC, CONTRACT + " ajout")]
    _, use_case = dedupe(texts)

    report = use_case.execute()

    assert report.groups == ((1, 2),)
    assert report.mixed_groups == {}


def test_rerun_clears_obsolete_group_ids() -> None:
    repository, use_case = dedupe([DocumentText(1, TOXIC, "alpha beta gamma delta")])

    use_case.execute()

    assert repository.groups == {1: None}


def test_split_is_refused_when_a_group_spans_both_folders() -> None:
    items = [SplitItem(1, TOXIC, "g1"), SplitItem(2, CLEAN, "g1")]
    use_case = AssignSplits(
        repository=InMemorySplitRepository(items), ratios=SplitRatios(80, 10, 10)
    )

    with pytest.raises(DatasetBlockedError):
        use_case.execute(seed=1)


def test_split_keeps_a_group_together() -> None:
    items = [SplitItem(i, TOXIC, "g1" if i < 5 else None) for i in range(30)]
    items += [SplitItem(100 + i, CLEAN) for i in range(30)]
    repository = InMemorySplitRepository(items)

    AssignSplits(repository=repository, ratios=SplitRatios(80, 10, 10)).execute(seed=1)

    assert len({repository.assignment[i] for i in range(5)}) == 1


def shortcuts(accuracy: float | None) -> CheckShortcuts:
    repository = InMemoryDatasetRepository([doc(1, TOXIC), doc(2, TOXIC), doc(3, CLEAN)])
    baseline = FakeShortcutBaseline(ShortcutScore(accuracy, 3, ("longueur",)))
    return CheckShortcuts(repository=repository, baseline=baseline, max_accuracy=0.75, seed=1)


def test_high_baseline_accuracy_raises_a_shortcut_alert() -> None:
    report = shortcuts(0.95).execute()

    assert report.suspicious
    assert report.majority_accuracy == pytest.approx(2 / 3)


def test_baseline_near_chance_is_not_suspicious() -> None:
    assert not shortcuts(0.5).execute().suspicious


def test_unmeasurable_baseline_is_not_reported_as_an_alert() -> None:
    assert not shortcuts(None).execute().suspicious
