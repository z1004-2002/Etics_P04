import copy
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import pytest

from etics.application.dto import AnonymizedDocument, Paragraph
from etics.application.errors import ExtractionRejectedError
from etics.application.use_cases.extract_contract import ExtractContract
from etics.domain.value_objects import ChiffrageStatus, ClauseType, ContractType
from tests.fakes.fakes import FakeLLMClient, FakePromptProvider, FixedClock

MOMENT = datetime(2026, 3, 1, 9, 30, tzinfo=UTC)
TEXTS = [
    "CONTRAT DE TRAVAIL A DUREE INDETERMINEE",
    "Entre la societe ACME et Madame [NOM].",
    "Article 1 - Fonctions",
    "Le salarie est engage comme developpeur.",
    "Article 2 - Remuneration",
    "Le salaire est de 1 400 euros brut par mois pour 28 heures par semaine.",
    "La periode d'essai est de quatre mois.",
]
DOCUMENT = AnonymizedDocument(
    "\n\n".join(TEXTS), tuple(Paragraph(f"P{i}", t) for i, t in enumerate(TEXTS, start=1))
)


def valid_response() -> dict[str, Any]:
    return {
        "clauses": [
            {"paragraph_ids": ["P3", "P4"], "clause_type": "exclusivite", "title": "Fonctions"},
            {"paragraph_ids": ["P5", "P6"], "clause_type": None, "title": "Rémunération"},
        ],
        "fields": {
            "contract_type": {"value": "CDI", "quote": "DUREE INDETERMINEE"},
            "salary_amount": {"value": 1400, "quote": "1 400 euros"},
            "salary_periodicity": {"value": "mensuel", "quote": "par mois"},
            "salary_gross_or_net": {"value": "brut", "quote": "euros brut"},
            "weekly_hours": {"value": 28, "quote": "28 heures par semaine"},
            "trial_period": {"value": 4, "unit": "mois", "quote": "quatre mois"},
        },
    }


def make_use_case(
    responses: list[dict[str, Any]], **options: int
) -> tuple[ExtractContract, FakeLLMClient]:
    llm = FakeLLMClient(responses)
    use_case = ExtractContract(
        llm=llm, prompts=FakePromptProvider(), clock=FixedClock(MOMENT), **options
    )
    return use_case, llm


def test_clause_text_is_rebuilt_by_the_code_from_original_paragraphs() -> None:
    use_case, llm = make_use_case([valid_response()])

    extraction = use_case.extract_from(DOCUMENT)

    assert [c.text for c in extraction.clauses] == [
        "Article 1 - Fonctions\n\nLe salarie est engage comme developpeur.",
        f"{TEXTS[4]}\n\n{TEXTS[5]}",
    ]
    assert extraction.clauses[0].clause_type is ClauseType.EXCLUSIVITY
    assert [c.position for c in extraction.clauses] == [1, 2]
    assert len(llm.calls) == 1


def test_llm_prompt_contains_numbered_paragraphs() -> None:
    use_case, llm = make_use_case([valid_response()])

    use_case.extract_from(DOCUMENT)

    user_message = llm.calls[0][1].content
    assert user_message.startswith("[P1] CONTRAT DE TRAVAIL")
    assert "[P6] Le salaire est de 1 400 euros" in user_message


def test_salary_is_computed_by_the_code() -> None:
    use_case, _ = make_use_case([valid_response()])

    contract = use_case.extract_from(DOCUMENT).contract

    assert contract.chiffrage_status is ChiffrageStatus.FIXED
    assert contract.monthly_gross_full_time == Decimal(1750)
    assert contract.hourly_gross_rate is not None
    assert abs(contract.hourly_gross_rate - Decimal("11.54")) < Decimal("0.01")


def test_contract_type_is_returned() -> None:
    use_case, _ = make_use_case([valid_response()])

    assert use_case.extract_from(DOCUMENT).contract_type is ContractType.CDI


def test_trial_period_in_months_is_not_converted_but_kept_in_details() -> None:
    use_case, _ = make_use_case([valid_response()])

    contract = use_case.extract_from(DOCUMENT).contract

    assert contract.trial_period_days is None
    assert contract.details["trial_period"] == {"value": 4.0, "unit": "mois"}


def test_trial_period_in_weeks_is_converted_exactly() -> None:
    response = valid_response()
    response["fields"]["trial_period"] = {"value": 2, "unit": "semaines", "quote": "quatre mois"}
    use_case, _ = make_use_case([response])

    assert use_case.extract_from(DOCUMENT).contract.trial_period_days == 14


def test_traceability_is_stored_in_details() -> None:
    use_case, _ = make_use_case([valid_response()])

    extraction = use_case.extract_from(DOCUMENT)

    details = extraction.contract.details
    assert details["model_id"] == "fake-model"
    assert details["prompt_version"] == "extraction_v1"
    assert details["extracted_at"] == MOMENT.isoformat()
    assert details["citations"]["salary_amount"] == {"quote": "1 400 euros", "paragraph_id": "P6"}
    assert extraction.clauses[0].details["paragraph_ids"] == ["P3", "P4"]
    assert details["uncovered_paragraphs"] == ["P1", "P2", "P7"]


@pytest.mark.parametrize("gross_or_net", ["net", None])
def test_net_or_unspecified_salary_is_not_convertible(gross_or_net: str | None) -> None:
    response = valid_response()
    if gross_or_net is None:
        del response["fields"]["salary_gross_or_net"]
    else:
        response["fields"]["salary_gross_or_net"] = {"value": "net", "quote": "euros brut"}
    use_case, _ = make_use_case([response])

    contract = use_case.extract_from(DOCUMENT).contract

    assert contract.chiffrage_status is ChiffrageStatus.NOT_CONVERTIBLE
    assert contract.monthly_gross_full_time is None


def test_invalid_response_is_repaired_once() -> None:
    use_case, llm = make_use_case([{"clauses": "oops"}, valid_response()])

    extraction = use_case.extract_from(DOCUMENT)

    assert len(llm.calls) == 2
    assert len(extraction.clauses) == 2
    repair_messages = llm.calls[1]
    assert repair_messages[-1].role == "user"
    assert "schéma" in repair_messages[-1].content


def test_quote_not_found_is_rejected_with_reason_after_one_repair() -> None:
    bad = valid_response()
    bad["fields"]["salary_amount"]["quote"] = "2 500 euros par mois"
    use_case, llm = make_use_case([bad, copy.deepcopy(bad)])

    with pytest.raises(ExtractionRejectedError, match="citation introuvable pour salary_amount"):
        use_case.extract_from(DOCUMENT)

    assert len(llm.calls) == 2


def test_quote_not_found_is_repaired_when_second_answer_is_valid() -> None:
    bad = valid_response()
    bad["fields"]["salary_amount"]["quote"] = "2 500 euros par mois"
    use_case, _ = make_use_case([bad, valid_response()])

    assert use_case.extract_from(DOCUMENT).contract.monthly_gross_full_time == Decimal(1750)


@pytest.mark.parametrize(
    ("clauses", "reason"),
    [
        ([{"paragraph_ids": ["P99"]}], "paragraphe inconnu : P99"),
        ([{"paragraph_ids": ["P3"]}, {"paragraph_ids": ["P3"]}], "deux clauses"),
        ([], "aucune clause"),
    ],
)
def test_invalid_paragraph_references_are_rejected(
    clauses: list[dict[str, Any]], reason: str
) -> None:
    bad = valid_response()
    bad["clauses"] = clauses
    use_case, _ = make_use_case([bad, copy.deepcopy(bad)])

    with pytest.raises(ExtractionRejectedError, match=reason):
        use_case.extract_from(DOCUMENT)


def test_llm_cannot_inject_clause_text() -> None:
    response = valid_response()
    response["clauses"][0]["text"] = "TEXTE INVENTE"
    use_case, _ = make_use_case([response, valid_response()])

    extraction = use_case.extract_from(DOCUMENT)

    assert "TEXTE INVENTE" not in extraction.clauses[0].text


def test_long_document_is_split_in_chunks_and_overlapping_clauses_are_merged() -> None:
    paragraphs = tuple(Paragraph(f"P{i}", "x" * 10) for i in range(1, 5))
    document = AnonymizedDocument("", paragraphs)
    responses = [
        {"clauses": [{"paragraph_ids": ["P1", "P2"]}], "fields": {}},
        {"clauses": [{"paragraph_ids": ["P2", "P3"]}], "fields": {}},
        {"clauses": [{"paragraph_ids": ["P3", "P4"]}], "fields": {}},
    ]
    use_case, llm = make_use_case(responses, max_chunk_chars=25, chunk_overlap=1)

    extraction = use_case.extract_from(document)

    assert len(llm.calls) == 3
    assert [c.details["paragraph_ids"] for c in extraction.clauses] == [["P1", "P2"], ["P3", "P4"]]
    assert extraction.contract.details["nb_chunks"] == 3


def test_plan_counts_calls_without_calling_the_llm() -> None:
    use_case, llm = make_use_case([])

    plan = use_case.plan(DOCUMENT)

    assert (plan.model_id, plan.nb_calls, plan.nb_cached) == ("fake-model", 1, 0)
    assert plan.estimated_prompt_tokens > 0
    assert llm.calls == []
