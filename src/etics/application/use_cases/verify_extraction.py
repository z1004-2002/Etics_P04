"""Échantillon de vérification manuelle de l'extraction et mesure de l'exactitude par champ."""

import random
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path

from etics.application.errors import VerificationSheetError
from etics.application.extraction_verification import (
    FieldAccuracy,
    VerificationRow,
    compute_accuracy,
)
from etics.application.ports.api_queries import ApiQueries
from etics.application.ports.verification_sheet import VerificationSheet
from etics.application.read_models import DocumentDetail, DocumentFilter, DocumentSummary

_PAGE = 200
_UNLABELLED = "inconnu"


class SampleForVerification:
    """Tire des documents par dossier (graine fixée) et écrit la feuille à compléter."""

    def __init__(
        self, *, queries: ApiQueries, sheet: VerificationSheet, fields: Sequence[str]
    ) -> None:
        self._queries = queries
        self._sheet = sheet
        self._fields = tuple(fields)

    def execute(self, path: Path, *, nb_documents: int, seed: int, overwrite: bool) -> int:
        """Renvoie le nombre de documents tirés ; l'effectif est réparti entre les dossiers."""
        by_label: dict[str, list[DocumentSummary]] = defaultdict(list)
        for summary in self._all_documents():
            by_label[summary.label_dataset or _UNLABELLED].append(summary)
        if not by_label:
            raise VerificationSheetError("Aucun document en base : lancer `etics ingest` d'abord.")
        per_label = max(1, nb_documents // len(by_label))
        rng = random.Random(seed)  # échantillonnage reproductible, pas de sécurité
        chosen = [
            summary
            for label in sorted(by_label)
            for summary in rng.sample(by_label[label], min(per_label, len(by_label[label])))
        ]
        rows = [row for summary in chosen for row in self._rows(summary.document_id)]
        self._sheet.write(rows, path, overwrite=overwrite)
        return len(chosen)

    def _all_documents(self) -> list[DocumentSummary]:
        documents: list[DocumentSummary] = []
        while True:
            page, total = self._queries.list_documents(
                DocumentFilter(), limit=_PAGE, offset=len(documents)
            )
            documents.extend(page)
            if not page or len(documents) >= total:
                return sorted(documents, key=lambda d: d.document_id)

    def _rows(self, document_id: int) -> list[VerificationRow]:
        detail = self._queries.get_document(document_id)
        if detail is None or detail.contract is None:
            return []
        return [_row(detail, name) for name in self._fields]


def _row(detail: DocumentDetail, name: str) -> VerificationRow:
    contract = detail.contract or {}
    value = contract.get(name)
    citation = ((contract.get("details") or {}).get("citations") or {}).get(name) or {}
    return VerificationRow(
        document_id=detail.document_id,
        filename=detail.filename,
        field=name,
        extracted="" if value is None else str(value),
        citation=str(citation.get("quote") or ""),
    )


class MeasureExtractionAccuracy:
    """Exactitude par champ sur les lignes dont la valeur vraie a été saisie."""

    def __init__(self, *, sheet: VerificationSheet) -> None:
        self._sheet = sheet

    def execute(self, path: Path) -> tuple[FieldAccuracy, ...]:
        return compute_accuracy(self._sheet.read(path))
