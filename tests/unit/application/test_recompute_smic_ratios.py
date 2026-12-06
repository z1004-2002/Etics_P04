from datetime import date
from decimal import Decimal

from etics.application.use_cases.recompute_smic_ratios import RecomputeReport, RecomputeSmicRatios
from etics.domain.entities import Contract, LegalReference
from tests.fakes.fakes import InMemoryContractRepository, InMemoryLegalReferenceRepository

SMIC = LegalReference(
    kind="valeur",
    name="smic_horaire_brut",
    value=Decimal("11.52"),
    valid_from=date(2023, 5, 1),
    valid_to=None,
)


def use_case(contracts: list[Contract]) -> tuple[RecomputeSmicRatios, InMemoryContractRepository]:
    repository = InMemoryContractRepository(contracts)
    references = InMemoryLegalReferenceRepository([SMIC])
    return (
        RecomputeSmicRatios(contracts=repository, references=references, name=SMIC.name),
        repository,
    )


def test_computes_the_ratio_from_the_value_covering_the_contract_date() -> None:
    contract = Contract(document_id=1, start_date=date(2023, 6, 1), hourly_gross_rate=Decimal("14"))
    use, repository = use_case([contract])

    report = use.execute()

    assert report == RecomputeReport(updated=1, skipped=0)
    assert repository.updates[1] == Decimal("14") / Decimal("11.52")


def test_leaves_the_ratio_empty_when_no_value_covers_the_date() -> None:
    contract = Contract(document_id=1, start_date=date(2020, 1, 1), hourly_gross_rate=Decimal("14"))
    use, repository = use_case([contract])

    report = use.execute()

    assert report == RecomputeReport(updated=0, skipped=1)
    assert repository.updates[1] is None


def test_leaves_the_ratio_empty_when_the_contract_date_is_unknown() -> None:
    contract = Contract(document_id=1, start_date=None, hourly_gross_rate=Decimal("14"))
    use, repository = use_case([contract])

    report = use.execute()

    assert report.skipped == 1
    assert repository.updates[1] is None


def test_contracts_without_hourly_rate_are_not_listed() -> None:
    contract = Contract(document_id=1, start_date=date(2023, 6, 1), hourly_gross_rate=None)
    use, repository = use_case([contract])

    report = use.execute()

    assert report == RecomputeReport(updated=0, skipped=0)
    assert repository.updates == {}
