import csv
import io

from etics.application.read_models import DisagreementRow, DocumentSummary
from etics.interfaces.api.csv_export import disagreements_csv, documents_csv


def _rows(csv_text: str) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(csv_text), delimiter=";"))


def test_documents_csv_has_one_row_per_document_with_the_expected_columns() -> None:
    items = [
        DocumentSummary(1, "a.pdf", "CDI", "dev", "toxique", "genere", 80, 75.0, "saine", 2),
        DocumentSummary(2, "b.pdf", "CDD", "train", "non_toxique", None, None, None),
    ]

    rows = _rows(documents_csv(items))

    assert [r["filename"] for r in rows] == ["a.pdf", "b.pdf"]
    assert rows[0]["max_level"] == "80"
    assert rows[1]["max_level"] == ""


def test_documents_csv_on_an_empty_list_has_only_the_header() -> None:
    rows = _rows(documents_csv([]))

    assert rows == []


def test_disagreements_csv_has_one_row_per_clause() -> None:
    items = [
        DisagreementRow(7, 1, "a.pdf", "Mobilité", "Texte", {"regles/-/-": 10}, 64, 3, False),
    ]

    rows = _rows(disagreements_csv(items))

    assert rows[0]["clause_title"] == "Mobilité"
    assert rows[0]["gap"] == "64"
    assert rows[0]["verified"] == "False"
