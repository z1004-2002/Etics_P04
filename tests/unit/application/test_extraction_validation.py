from typing import Any

import pytest

from etics.application.chunking import split_into_chunks
from etics.application.dto import Paragraph
from etics.application.extraction_validation import validate_extraction

PARAGRAPHS = [
    Paragraph("P1", "Le salaire est de 1  400 euros"),
    Paragraph("P2", "brut par mois pour 35 heures."),
]


def response(**fields: Any) -> dict[str, Any]:
    return {"clauses": [{"paragraph_ids": ["P1"]}], "fields": fields}


def test_quote_with_different_whitespace_is_accepted() -> None:
    outcome = validate_extraction(
        response(salary_amount={"value": 1400, "quote": "1 400 euros"}), PARAGRAPHS
    )

    assert outcome.problems == ()
    assert outcome.citations["salary_amount"] == "P1"


def test_quote_spanning_two_paragraphs_is_accepted_without_paragraph_id() -> None:
    outcome = validate_extraction(
        response(salary_amount={"value": 1400, "quote": "euros brut par mois"}), PARAGRAPHS
    )

    assert outcome.problems == ()
    assert outcome.citations["salary_amount"] is None


@pytest.mark.parametrize(
    ("fields", "reason"),
    [
        ({"weekly_hours": {"value": 0, "quote": "35 heures"}}, "hebdomadaire"),
        ({"weekly_hours": {"value": 200, "quote": "35 heures"}}, "hebdomadaire"),
        ({"variable_pay_pct": {"value": 120, "quote": "35 heures"}}, "pourcentage"),
        ({"salary_amount": {"value": -5, "quote": "1 400 euros"}}, "négative"),
        ({"start_date": {"value": "01/02/2026", "quote": "35 heures"}}, "date invalide"),
        ({"salary_months_in_year": {"value": 12.5, "quote": "35 heures"}}, "nombre de mois"),
    ],
)
def test_implausible_values_are_reported(fields: dict[str, Any], reason: str) -> None:
    outcome = validate_extraction(response(**fields), PARAGRAPHS)

    assert outcome.response is None
    assert any(reason in problem for problem in outcome.problems)


def test_end_date_before_start_date_is_reported() -> None:
    outcome = validate_extraction(
        response(
            start_date={"value": "2026-05-01", "quote": "35 heures"},
            end_date={"value": "2026-04-01", "quote": "35 heures"},
        ),
        PARAGRAPHS,
    )

    assert any("fin précède" in problem for problem in outcome.problems)


def test_unknown_field_is_a_schema_problem() -> None:
    outcome = validate_extraction(response(invented={"value": 1, "quote": "x"}), PARAGRAPHS)

    assert outcome.response is None
    assert outcome.problems[0].startswith("schéma")


def test_chunking_keeps_oversized_paragraph_alone() -> None:
    paragraphs = [Paragraph("P1", "x" * 50), Paragraph("P2", "y")]

    chunks = split_into_chunks(paragraphs, max_chars=10, overlap=0)

    assert [[p.paragraph_id for p in chunk] for chunk in chunks] == [["P1"], ["P2"]]


def test_single_chunk_when_document_is_short() -> None:
    assert len(split_into_chunks(PARAGRAPHS, max_chars=1000, overlap=3)) == 1
