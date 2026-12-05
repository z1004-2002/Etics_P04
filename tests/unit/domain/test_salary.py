from decimal import Decimal

import pytest

from etics.domain.errors import InvalidValueError
from etics.domain.services.salary import SalaryInput, SalaryNormalizer
from etics.domain.value_objects import ChiffrageStatus, Periodicity

D = Decimal
normalizer = SalaryNormalizer()


def approx(value: Decimal | None, expected: str) -> bool:
    return value is not None and abs(value - D(expected)) < D("0.01")


def test_monthly_part_time_gives_full_time_equivalent_and_hourly_rate() -> None:
    result = normalizer.normalize(
        SalaryInput(D(1400), periodicity=Periodicity.MONTHLY, weekly_hours=D(28))
    )

    assert result.status is ChiffrageStatus.FIXED
    assert result.monthly_full_time == D(1750)
    assert approx(result.hourly_rate, "11.54")


def test_monthly_full_time_hourly_rate() -> None:
    result = normalizer.normalize(
        SalaryInput(D(2000), periodicity=Periodicity.MONTHLY, weekly_hours=D(35))
    )

    assert result.monthly_full_time == D(2000)
    assert approx(result.hourly_rate, "13.19")


def test_annual_is_divided_by_number_of_months() -> None:
    result = normalizer.normalize(
        SalaryInput(D(26000), periodicity=Periodicity.ANNUAL, weekly_hours=D(35), months_in_year=13)
    )

    assert result.monthly_full_time == D(2000)


def test_hourly_converts_to_full_time_monthly() -> None:
    result = normalizer.normalize(SalaryInput(D(12), periodicity=Periodicity.HOURLY))

    assert approx(result.monthly_full_time, "1820")
    assert result.hourly_rate == D(12)


def test_weekly_converts_to_monthly() -> None:
    result = normalizer.normalize(
        SalaryInput(D(400), periodicity=Periodicity.WEEKLY, weekly_hours=D(35))
    )

    assert approx(result.monthly_full_time, "1733.33")


def test_missing_weekly_hours_gives_no_hourly_rate() -> None:
    result = normalizer.normalize(SalaryInput(D(2000), periodicity=Periodicity.MONTHLY))

    assert result.status is ChiffrageStatus.FIXED
    assert result.hourly_rate is None


def test_range_converts_both_bounds() -> None:
    result = normalizer.normalize(
        SalaryInput(
            D(2000), amount_max=D(2500), periodicity=Periodicity.MONTHLY, weekly_hours=D(35)
        )
    )

    assert result.status is ChiffrageStatus.RANGE
    assert result.monthly_full_time == D(2000)
    assert result.monthly_full_time_max == D(2500)


def test_refers_to_agreement_without_amount() -> None:
    result = normalizer.normalize(SalaryInput(refers_to_agreement=True))

    assert result.status is ChiffrageStatus.REFERS_TO_AGREEMENT
    assert result.monthly_full_time is None


def test_unspecified_without_amount() -> None:
    assert normalizer.normalize(SalaryInput()).status is ChiffrageStatus.UNSPECIFIED


@pytest.mark.parametrize(
    "salary",
    [
        SalaryInput(D(50000), periodicity=Periodicity.ANNUAL, is_day_package=True),
        SalaryInput(D(1800), periodicity=Periodicity.MONTHLY, is_gross=False),
        SalaryInput(D(1800)),
    ],
    ids=["forfait_jours", "net", "sans_periodicite"],
)
def test_not_convertible_cases(salary: SalaryInput) -> None:
    result = normalizer.normalize(salary)

    assert result.status is ChiffrageStatus.NOT_CONVERTIBLE
    assert result.monthly_full_time is None
    assert result.hourly_rate is None


def test_non_positive_weekly_hours_is_rejected() -> None:
    with pytest.raises(InvalidValueError):
        normalizer.normalize(
            SalaryInput(D(1000), periodicity=Periodicity.MONTHLY, weekly_hours=D(0))
        )
