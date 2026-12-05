"""Objets de lecture et rapports du contrôle du jeu de données (M13)."""

from collections.abc import Mapping
from dataclasses import dataclass

from etics.domain.value_objects import LabelDataset

UNLABELED = "sans_etiquette"
UNKNOWN = "inconnu"


@dataclass(frozen=True)
class DatasetDocument:
    """Métadonnées d'un document utiles au contrôle du jeu (sans son texte)."""

    document_id: int
    label: LabelDataset | None
    origin: str | None
    contract_type: str | None
    group_id: str | None
    split: str | None
    text_length: int


@dataclass(frozen=True)
class DocumentText:
    document_id: int
    label: LabelDataset | None
    text: str


@dataclass(frozen=True)
class DatasetReport:
    """Équilibre des classes ; `mixed_groups` est bloquant."""

    total: int
    by_label: Mapping[str, int]
    by_origin: Mapping[str, Mapping[str, int]]
    by_contract_type: Mapping[str, Mapping[str, int]]
    mixed_groups: Mapping[str, tuple[int, ...]]
    grouped_documents: int


@dataclass(frozen=True)
class DedupeReport:
    threshold: float
    ngram: int
    nb_documents: int
    groups: tuple[tuple[int, ...], ...]
    mixed_groups: Mapping[str, tuple[int, ...]]


@dataclass(frozen=True)
class ShortcutScore:
    """Score du classifieur de référence (validation croisée groupée) ; `None` si trop petit."""

    accuracy: float | None
    folds: int
    features: tuple[str, ...]


@dataclass(frozen=True)
class ShortcutReport:
    nb_documents: int
    score: ShortcutScore
    majority_accuracy: float
    max_accuracy: float

    @property
    def suspicious(self) -> bool:
        return self.score.accuracy is not None and self.score.accuracy > self.max_accuracy
