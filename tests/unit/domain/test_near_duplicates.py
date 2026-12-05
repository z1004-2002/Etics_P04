import pytest

from etics.domain.errors import InvalidValueError
from etics.domain.services.near_duplicates import group_near_duplicates, jaccard, shingles
from etics.domain.services.splitting import SplitItem, mixed_label_groups
from etics.domain.value_objects import LabelDataset

BASE = "le salarié est engagé en qualité de technicien pour une durée indéterminée " * 3


def test_jaccard_of_identical_sets_is_one_and_of_disjoint_sets_is_zero() -> None:
    assert jaccard(shingles("a b c d", 2), shingles("A B C D", 2)) == 1.0
    assert jaccard(shingles("a b c", 2), shingles("x y z", 2)) == 0.0


def test_text_shorter_than_the_ngram_is_one_shingle() -> None:
    assert shingles("a b", 3) == frozenset({"a b"})


def test_near_duplicate_text_is_grouped_and_unrelated_text_is_not() -> None:
    texts = {1: BASE, 2: BASE + " article supplémentaire", 3: "tout autre contenu sans rapport ici"}

    groups = group_near_duplicates(texts, threshold=0.8, ngram=3)

    assert groups == [(1, 2)]


def test_similarity_is_transitive_through_a_chain() -> None:
    first = " ".join(f"mot{i}" for i in range(40))
    second = " ".join(f"mot{i}" for i in range(5, 45))
    third = " ".join(f"mot{i}" for i in range(10, 50))

    groups = group_near_duplicates({1: first, 2: second, 3: third}, threshold=0.6, ngram=2)

    assert groups == [(1, 2, 3)]


@pytest.mark.parametrize(("threshold", "ngram"), [(0.0, 3), (1.5, 3), (0.8, 0)])
def test_invalid_parameters_are_refused(threshold: float, ngram: int) -> None:
    with pytest.raises(InvalidValueError):
        group_near_duplicates({1: "a"}, threshold=threshold, ngram=ngram)


def test_group_spanning_both_labels_is_reported_as_mixed() -> None:
    items = [
        SplitItem(1, LabelDataset.TOXIC, "g1"),
        SplitItem(2, LabelDataset.NON_TOXIC, "g1"),
        SplitItem(3, LabelDataset.TOXIC, "g3"),
        SplitItem(4, LabelDataset.TOXIC, "g3"),
        SplitItem(5, LabelDataset.TOXIC),
    ]

    assert mixed_label_groups(items) == {"g1": (1, 2)}
