"""Contrôle du jeu de données : équilibre, quasi-doublons, raccourcis de style (M13)."""

import logging
from collections import Counter, defaultdict
from collections.abc import Sequence

from etics.application.dataset import (
    UNKNOWN,
    UNLABELED,
    DatasetDocument,
    DatasetReport,
    DedupeReport,
    ShortcutReport,
)
from etics.application.errors import NotFoundError
from etics.application.ports.dataset_repository import DatasetRepository, ShortcutBaseline
from etics.domain.services.near_duplicates import group_near_duplicates
from etics.domain.services.splitting import SplitItem, mixed_label_groups

logger = logging.getLogger(__name__)


def mixed_groups_of(documents: Sequence[DatasetDocument]) -> dict[str, tuple[int, ...]]:
    items = [SplitItem(d.document_id, d.label, d.group_id) for d in documents if d.label]
    return mixed_label_groups(items)


def _label(document: DatasetDocument) -> str:
    return document.label.value if document.label else UNLABELED


def _crosstab(documents: Sequence[DatasetDocument], attribute: str) -> dict[str, dict[str, int]]:
    table: dict[str, Counter[str]] = defaultdict(Counter)
    for document in documents:
        table[getattr(document, attribute) or UNKNOWN][_label(document)] += 1
    return {key: dict(counts) for key, counts in sorted(table.items())}


class AnalyzeDataset:
    """Nombre de documents par classe, origine et type de contrat ; fuites de groupes."""

    def __init__(self, *, repository: DatasetRepository) -> None:
        self._repository = repository

    def execute(self) -> DatasetReport:
        documents = self._repository.list_documents()
        if not documents:
            raise NotFoundError("Aucun document en base : lancer d'abord `etics ingest`.")
        return DatasetReport(
            total=len(documents),
            by_label=dict(Counter(_label(d) for d in documents)),
            by_origin=_crosstab(documents, "origin"),
            by_contract_type=_crosstab(documents, "contract_type"),
            mixed_groups=mixed_groups_of(documents),
            grouped_documents=sum(d.group_id is not None for d in documents),
        )


class GroupNearDuplicates:
    """Recalcule `group_id` pour tous les documents ; un groupe sur deux dossiers est bloquant."""

    def __init__(self, *, repository: DatasetRepository, threshold: float, ngram: int) -> None:
        self._repository = repository
        self._threshold = threshold
        self._ngram = ngram

    def execute(self) -> DedupeReport:
        texts = self._repository.list_texts()
        if not texts:
            raise NotFoundError("Aucun document en base : lancer d'abord `etics ingest`.")
        groups = group_near_duplicates(
            {t.document_id: t.text for t in texts}, threshold=self._threshold, ngram=self._ngram
        )
        names = {doc_id: f"g{group[0]}" for group in groups for doc_id in group}
        self._repository.assign_groups({t.document_id: names.get(t.document_id) for t in texts})
        labels = {t.document_id: t.label for t in texts}
        items = [SplitItem(i, label, names[i]) for i in names if (label := labels[i]) is not None]
        return DedupeReport(
            self._threshold, self._ngram, len(texts), tuple(groups), mixed_label_groups(items)
        )


class CheckShortcuts:
    """Un classifieur très simple qui « devine » le dossier trahit une fuite de style."""

    def __init__(
        self,
        *,
        repository: DatasetRepository,
        baseline: ShortcutBaseline,
        max_accuracy: float,
        seed: int,
    ) -> None:
        self._repository = repository
        self._baseline = baseline
        self._max_accuracy = max_accuracy
        self._seed = seed

    def execute(self) -> ShortcutReport:
        documents = [d for d in self._repository.list_documents() if d.label is not None]
        if not documents:
            raise NotFoundError("Aucun document étiqueté en base : lancer d'abord `etics ingest`.")
        counts = Counter(d.label for d in documents)
        score = self._baseline.evaluate(documents, seed=self._seed)
        return ShortcutReport(
            len(documents), score, max(counts.values()) / len(documents), self._max_accuracy
        )
