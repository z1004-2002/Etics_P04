"""Schéma de sortie du LLM pour l'extraction : clauses = ids de paragraphes, champs + citations."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from etics.domain.value_objects import ClauseType, ContractType, Periodicity


class Evidence(BaseModel):
    """Valeur extraite et citation exacte du document qui la soutient."""

    model_config = ConfigDict(extra="forbid")

    quote: str = Field(description="Citation exacte, mot pour mot, copiée du contrat")


class TextEvidence(Evidence):
    value: str


class NumberEvidence(Evidence):
    value: float


class BoolEvidence(Evidence):
    value: bool


class DurationEvidence(Evidence):
    value: float
    unit: Literal["jours", "semaines", "mois"]


class PeriodicityEvidence(Evidence):
    value: Periodicity


class GrossNetEvidence(Evidence):
    value: Literal["brut", "net"]


class ContractTypeEvidence(Evidence):
    value: ContractType


class ContractFields(BaseModel):
    """Champs du contrat ; `null` quand l'information est absente (jamais devinée)."""

    model_config = ConfigDict(extra="forbid")

    contract_type: ContractTypeEvidence | None = None
    employer_name: TextEvidence | None = None
    job_title: TextEvidence | None = None
    start_date: TextEvidence | None = Field(default=None, description="Date ISO AAAA-MM-JJ")
    end_date: TextEvidence | None = Field(default=None, description="Date ISO AAAA-MM-JJ")
    trial_period: DurationEvidence | None = None
    notice: DurationEvidence | None = None
    weekly_hours: NumberEvidence | None = None
    day_package: BoolEvidence | None = None
    paid_leave_days: NumberEvidence | None = None
    salary_amount: NumberEvidence | None = None
    salary_amount_max: NumberEvidence | None = None
    salary_periodicity: PeriodicityEvidence | None = None
    salary_gross_or_net: GrossNetEvidence | None = None
    salary_months_in_year: NumberEvidence | None = None
    salary_refers_to_agreement: BoolEvidence | None = None
    variable_pay_pct: NumberEvidence | None = None


class ClauseGrouping(BaseModel):
    """Une clause = des paragraphes numérotés ; le texte est reconstruit par le code."""

    model_config = ConfigDict(extra="forbid")

    paragraph_ids: list[str] = Field(min_length=1)
    clause_type: ClauseType | None = None
    title: str | None = None


class ExtractionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    clauses: list[ClauseGrouping]
    fields: ContractFields


def extraction_json_schema() -> dict[str, object]:
    return ExtractionResponse.model_json_schema()
