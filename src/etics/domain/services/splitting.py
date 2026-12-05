"""Découpage train/dev/test par document : stratifié par étiquette, groupé, reproductible."""

import random
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

from etics.domain.errors import InvalidValueError
from etics.domain.value_objects import LabelDataset, Split

FULL_PERCENT = 100


@dataclass(frozen=True)
class SplitItem:
    """Document à répartir ; sans `group_id`, il forme son propre groupe."""

    document_id: int
    label: LabelDataset
    group_id: str | None = None


@dataclass(frozen=True)
class SplitRatios:
    """Pourcentages de documents par jeu (somme = 100, chacun > 0)."""

    train: int
    dev: int
    test: int

    def __post_init__(self) -> None:
        shares = (self.train, self.dev, self.test)
        if min(shares) <= 0 or sum(shares) != FULL_PERCENT:
            raise InvalidValueError(f"Pourcentages de split invalides (somme 100, > 0) : {shares}")

    def share(self, split: Split) -> int:
        return {Split.TRAIN: self.train, Split.DEV: self.dev, Split.TEST: self.test}[split]


def assign_splits(items: Sequence[SplitItem], ratios: SplitRatios, seed: int) -> dict[int, Split]:
    """Un groupe entier va dans un seul jeu ; chaque étiquette est répartie séparément."""
    assignment: dict[int, Split] = {}
    for label in LabelDataset:
        members = [item for item in items if item.label is label]
        assignment.update(_assign_label(members, ratios, seed, label))
    return assignment


def _assign_label(
    members: Sequence[SplitItem], ratios: SplitRatios, seed: int, label: LabelDataset
) -> dict[int, Split]:
    groups: dict[str, list[int]] = defaultdict(list)
    for item in members:
        groups[item.group_id or f"document:{item.document_id}"].append(item.document_id)
    keys = sorted(groups)
    random.Random(f"{seed}:{label.value}").shuffle(keys)
    keys.sort(key=lambda key: -len(groups[key]))  # tri stable : les gros groupes d'abord
    targets = {split: len(members) * ratios.share(split) / FULL_PERCENT for split in Split}
    counts = dict.fromkeys(Split, 0)
    result: dict[int, Split] = {}
    for key in keys:
        chosen = max(Split, key=lambda split: targets[split] - counts[split])
        counts[chosen] += len(groups[key])
        result.update(dict.fromkeys(groups[key], chosen))
    return result


def mixed_label_groups(items: Sequence[SplitItem]) -> dict[str, tuple[int, ...]]:
    """Groupes dont les documents portent des étiquettes différentes (fuite entre dossiers)."""
    labels: dict[str, set[LabelDataset]] = defaultdict(set)
    members: dict[str, list[int]] = defaultdict(list)
    for item in items:
        if item.group_id:
            labels[item.group_id].add(item.label)
            members[item.group_id].append(item.document_id)
    return {key: tuple(sorted(ids)) for key, ids in members.items() if len(labels[key]) > 1}
