"""Construction du `Contract` à partir des champs validés ; les calculs sont faits par le code."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from etics.application.extraction_schema import ContractFields, DurationEvidence, Evidence
from etics.domain.entities import Contract
from etics.domain.services.salary import SalaryInput, SalaryNormalizer
from etics.domain.value_objects import ContractType

DAYS_PER_WEEK = 7


@dataclass(frozen=True)
class BuiltContract:
    contract: Contract
    contract_type: ContractType | None


def build_contract(
    fields: ContractFields, citations: Mapping[str, str | None], details: Mapping[str, Any]
) -> BuiltContract:
    salary = SalaryNormalizer().normalize(_salary_input(fields))
    contract = Contract(
        employer_name=_value(fields.employer_name),
        job_title=_value(fields.job_title),
        start_date=_date(fields.start_date),
        end_date=_date(fields.end_date),
        trial_period_days=_duration_in_days(fields.trial_period),
        notice_days=_duration_in_days(fields.notice),
        weekly_hours=_decimal(fields.weekly_hours),
        day_package=_value(fields.day_package),
        paid_leave_days=_decimal(fields.paid_leave_days),
        gross_or_net=_value(fields.salary_gross_or_net),
        monthly_gross_full_time=salary.monthly_full_time,
        hourly_gross_rate=salary.hourly_rate,
        variable_pay_pct=_decimal(fields.variable_pay_pct),
        chiffrage_status=salary.status,
        details={**details, "citations": _citation_details(fields, citations), **_raw(fields)},
    )
    return BuiltContract(contract, _value(fields.contract_type))


def _value(evidence: Any) -> Any:
    return None if evidence is None else evidence.value


def _decimal(evidence: Evidence | None) -> Decimal | None:
    value = _value(evidence)
    return None if value is None else Decimal(str(value))


def _date(evidence: Evidence | None) -> date | None:
    value = _value(evidence)
    return None if value is None else date.fromisoformat(value)


def _duration_in_days(duration: DurationEvidence | None) -> int | None:
    """Jours et semaines sont convertis exactement ; les mois ne le sont pas (aucune convention)."""
    if duration is None or duration.value != int(duration.value):
        return None
    if duration.unit == "jours":
        return int(duration.value)
    if duration.unit == "semaines":
        return int(duration.value) * DAYS_PER_WEEK
    return None


def _salary_input(fields: ContractFields) -> SalaryInput:
    months = fields.salary_months_in_year
    return SalaryInput(
        amount=_decimal(fields.salary_amount),
        amount_max=_decimal(fields.salary_amount_max),
        periodicity=_value(fields.salary_periodicity),
        weekly_hours=_decimal(fields.weekly_hours),
        months_in_year=int(months.value) if months is not None else 12,
        is_gross=_value(fields.salary_gross_or_net) == "brut",
        is_day_package=bool(_value(fields.day_package)),
        refers_to_agreement=bool(_value(fields.salary_refers_to_agreement)),
    )


def _citation_details(
    fields: ContractFields, citations: Mapping[str, str | None]
) -> dict[str, dict[str, str | None]]:
    result: dict[str, dict[str, str | None]] = {}
    for name in type(fields).model_fields:
        evidence = getattr(fields, name)
        if isinstance(evidence, Evidence):
            result[name] = {"quote": evidence.quote, "paragraph_id": citations.get(name)}
    return result


def _raw(fields: ContractFields) -> dict[str, Any]:
    """Durées brutes (unité d'origine), utiles quand la conversion en jours est refusée."""
    return {
        name: {"value": d.value, "unit": d.unit}
        for name in ("trial_period", "notice")
        if (d := getattr(fields, name)) is not None
    }
