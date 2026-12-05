from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from etics.application.dto import AnonymizedDocument, ContractExtraction, Paragraph
from etics.application.use_cases.compute_quality import ComputeQuality, QualityConfig
from etics.domain.entities import Contract
from etics.domain.value_objects import ChiffrageStatus, ContractType

DOCUMENT = AnonymizedDocument("Essai de  2 mois.\n\nSalaire 2 000 euros.", (Paragraph("P1", "x"),))
TRACKED = ("job_title", "trial_period_days", "weekly_hours", "start_date")


def quality(
    mandatory: dict[ContractType, tuple[str, ...]] | None = None,
) -> ComputeQuality:
    return ComputeQuality(config=QualityConfig(TRACKED, mandatory or {}))


def run(
    contract: Contract,
    contract_type: ContractType | None = ContractType.CDI,
    mandatory: dict[ContractType, tuple[str, ...]] | None = None,
) -> Any:
    extraction = ContractExtraction((), contract, contract_type)
    return quality(mandatory).execute(DOCUMENT, extraction)


def rules(report: Any) -> list[str]:
    return [f.rule for f in report.findings]


def test_completeness_is_the_share_of_tracked_fields_filled() -> None:
    report = run(Contract(job_title="Dev", trial_period_days=30))

    assert report.completeness_pct == Decimal("50.00")
    assert rules(report).count("champ_manquant") == 2


def test_completeness_is_none_without_tracked_fields() -> None:
    extraction = ContractExtraction((), Contract(), ContractType.CDI)

    report = ComputeQuality(config=QualityConfig((), {})).execute(DOCUMENT, extraction)

    assert report.completeness_pct is None


def test_missing_fields_are_warnings_not_blocking() -> None:
    report = run(Contract())

    assert report.blocking == ()


def test_mandatory_mentions_come_from_the_configuration_by_contract_type() -> None:
    mandatory = {ContractType.CDD: ("end_date",), ContractType.CDI: ()}

    cdd = run(Contract(), ContractType.CDD, mandatory)
    cdi = run(Contract(), ContractType.CDI, mandatory)

    assert "mention_obligatoire_absente" in rules(cdd)
    assert "mention_obligatoire_absente" not in rules(cdi)


def test_unknown_contract_type_is_reported() -> None:
    assert "type_contrat_absent" in rules(run(Contract(), None))


@pytest.mark.parametrize(
    "contract",
    [
        Contract(weekly_hours=Decimal(0)),
        Contract(weekly_hours=Decimal(169)),
        Contract(paid_leave_days=Decimal(-1)),
        Contract(variable_pay_pct=Decimal(101)),
        Contract(hourly_gross_rate=Decimal(0)),
        Contract(start_date=date(2026, 5, 1), end_date=date(2026, 4, 1)),
    ],
)
def test_out_of_range_values_are_blocking(contract: Contract) -> None:
    report = run(contract)

    assert [f.rule for f in report.blocking] == ["valeur_hors_plage"]


def test_plausible_values_raise_nothing_blocking() -> None:
    contract = Contract(weekly_hours=Decimal(35), variable_pay_pct=Decimal(10), trial_period_days=0)

    assert run(contract).blocking == ()


def test_citation_found_after_whitespace_normalization_is_accepted() -> None:
    contract = Contract(details={"citations": {"trial": {"quote": "Essai de 2 mois."}}})

    assert run(contract).blocking == ()


def test_missing_citation_is_blocking() -> None:
    contract = Contract(details={"citations": {"salary": {"quote": "Salaire 9 999 euros"}}})

    report = run(contract)

    assert [f.rule for f in report.blocking] == ["citation_introuvable"]


@pytest.mark.parametrize(
    "status",
    [
        ChiffrageStatus.UNSPECIFIED,
        ChiffrageStatus.NOT_CONVERTIBLE,
        ChiffrageStatus.REFERS_TO_AGREEMENT,
    ],
)
def test_unpriced_salary_is_a_warning(status: ChiffrageStatus) -> None:
    assert "salaire_non_chiffre" in rules(run(Contract(chiffrage_status=status)))


def test_priced_salary_has_no_salary_warning() -> None:
    assert "salaire_non_chiffre" not in rules(run(Contract(chiffrage_status=ChiffrageStatus.FIXED)))
