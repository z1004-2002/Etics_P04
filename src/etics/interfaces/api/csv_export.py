"""Export CSV des listes de l'API (mise en forme uniquement, aucune logique métier)."""

import csv
import io

from etics.application.read_models import DisagreementRow, DocumentSummary

_DOCUMENT_COLUMNS = (
    "id",
    "filename",
    "contract_type",
    "split",
    "label_dataset",
    "origin",
    "max_level",
    "verdict_type",
    "nb_toxic_clauses",
    "completeness_pct",
)
_DISAGREEMENT_COLUMNS = (
    "clause_id",
    "document_id",
    "filename",
    "clause_title",
    "gap",
    "nb_types",
    "verified",
)


Row = dict[str, object]


def _write(columns: tuple[str, ...], rows: list[Row]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, delimiter=";")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def documents_csv(items: list[DocumentSummary]) -> str:
    rows: list[Row] = [
        {
            "id": item.document_id,
            "filename": item.filename,
            "contract_type": item.contract_type,
            "split": item.split,
            "label_dataset": item.label_dataset,
            "origin": item.origin,
            "max_level": item.max_level,
            "verdict_type": item.verdict_type,
            "nb_toxic_clauses": item.nb_toxic_clauses,
            "completeness_pct": item.completeness_pct,
        }
        for item in items
    ]
    return _write(_DOCUMENT_COLUMNS, rows)


def disagreements_csv(items: list[DisagreementRow]) -> str:
    rows: list[Row] = [
        {
            "clause_id": item.clause_id,
            "document_id": item.document_id,
            "filename": item.filename,
            "clause_title": item.clause_title,
            "gap": item.gap,
            "nb_types": item.nb_types,
            "verified": item.verified,
        }
        for item in items
    ]
    return _write(_DISAGREEMENT_COLUMNS, rows)
