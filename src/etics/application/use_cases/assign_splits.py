"""Découpage provisoire train/dev/test (M8) ; M13 le complétera (quasi-doublons)."""

import logging
from collections import Counter

from etics.application.dto import SplitReport
from etics.application.errors import NotFoundError
from etics.application.ports.detection_repository import SplitRepository
from etics.domain.services.splitting import SplitRatios, assign_splits
from etics.domain.value_objects import LabelDataset, Split

logger = logging.getLogger(__name__)


class AssignSplits:
    """Répartit les documents étiquetés par dossier ; sans étiquette, un document est écarté."""

    def __init__(self, *, repository: SplitRepository, ratios: SplitRatios) -> None:
        self._repository = repository
        self._ratios = ratios

    def execute(self, *, seed: int) -> SplitReport:
        items = self._repository.list_labeled()
        if not items:
            raise NotFoundError("Aucun document étiqueté en base : lancer d'abord `etics ingest`.")
        assignment = assign_splits(items, self._ratios, seed)
        self._repository.assign(assignment)
        unlabeled = self._repository.count_unlabeled()
        if unlabeled:
            logger.warning("%d document(s) sans étiquette de dossier : hors split.", unlabeled)
        label_of = {item.document_id: item.label for item in items}
        counts = Counter((split, label_of[doc_id]) for doc_id, split in assignment.items())
        return SplitReport(
            counts={
                split: {label: counts[(split, label)] for label in LabelDataset} for split in Split
            },
            unlabeled=unlabeled,
        )
