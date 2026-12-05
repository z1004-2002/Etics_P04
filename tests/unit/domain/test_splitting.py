from collections import Counter

import pytest

from etics.domain.errors import InvalidValueError
from etics.domain.services.splitting import SplitItem, SplitRatios, assign_splits
from etics.domain.value_objects import LabelDataset, Split

RATIOS = SplitRatios(80, 10, 10)


def corpus(per_label: int = 100) -> list[SplitItem]:
    toxic = [SplitItem(i, LabelDataset.TOXIC) for i in range(per_label)]
    healthy = [SplitItem(1000 + i, LabelDataset.NON_TOXIC) for i in range(per_label)]
    return toxic + healthy


def test_each_label_is_split_80_10_10() -> None:
    items = corpus()

    assignment = assign_splits(items, RATIOS, seed=42)

    counts = Counter((assignment[i.document_id], i.label) for i in items)
    for label in LabelDataset:
        assert counts[(Split.TRAIN, label)] == 80
        assert counts[(Split.DEV, label)] == 10
        assert counts[(Split.TEST, label)] == 10


def test_same_seed_gives_the_same_split_and_another_seed_a_different_one() -> None:
    items = corpus()

    first = assign_splits(items, RATIOS, seed=42)

    assert assign_splits(items, RATIOS, seed=42) == first
    assert assign_splits(items, RATIOS, seed=7) != first


def test_a_group_is_never_split_across_sets() -> None:
    items = [SplitItem(i, LabelDataset.TOXIC, group_id=f"g{i // 4}") for i in range(40)]
    items += [SplitItem(100 + i, LabelDataset.NON_TOXIC, group_id=f"h{i // 4}") for i in range(40)]

    assignment = assign_splits(items, RATIOS, seed=1)

    for item in items:
        mates = [i for i in items if i.group_id == item.group_id]
        assert {assignment[m.document_id] for m in mates} == {assignment[item.document_id]}


def test_every_document_is_assigned_exactly_once() -> None:
    items = corpus(per_label=13)

    assignment = assign_splits(items, RATIOS, seed=3)

    assert set(assignment) == {i.document_id for i in items}


@pytest.mark.parametrize("shares", [(70, 20, 20), (100, 0, 0), (80, 10, 9)])
def test_invalid_ratios_are_refused(shares: tuple[int, int, int]) -> None:
    with pytest.raises(InvalidValueError):
        SplitRatios(*shares)
