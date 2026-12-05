"""Entités du domaine (annexe A du cahier des charges), immuables."""

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from etics.domain.value_objects import (
    AssessmentSource,
    ChiffrageStatus,
    ClauseType,
    ContractType,
    LabelDataset,
    Origin,
    Split,
    ToxicityLevel,
    ToxicityType,
)


@dataclass(frozen=True)
class Document:
    """Fichier source ; `label_dataset` est une étiquette de document, jamais de clause."""

    sha256: str
    filename: str
    file_format: str
    text_clean: str
    document_id: int | None = None
    origin: Origin | None = None
    label_dataset: LabelDataset | None = None
    group_id: str | None = None
    contract_type: ContractType | None = None
    nb_pages: int | None = None
    ocr_used: bool = False
    split: Split | None = None
    source_url: str | None = None
    collected_at: datetime | None = None


@dataclass(frozen=True)
class Clause:
    """Clause dont le texte est reconstruit par le code, jamais recopié par un LLM."""

    position: int
    text: str
    clause_id: int | None = None
    document_id: int | None = None
    title: str | None = None
    theme: str | None = None
    clause_type: ClauseType | None = None
    page: int | None = None
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Contract:
    """Champs structurés du contrat ; `None` = information absente."""

    document_id: int | None = None
    employer_name: str | None = None
    job_title: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    trial_period_days: int | None = None
    notice_days: int | None = None
    weekly_hours: Decimal | None = None
    day_package: bool | None = None
    paid_leave_days: Decimal | None = None
    gross_or_net: str | None = None
    monthly_gross_full_time: Decimal | None = None
    hourly_gross_rate: Decimal | None = None
    variable_pay_pct: Decimal | None = None
    smic_ratio: Decimal | None = None
    chiffrage_status: ChiffrageStatus | None = None
    completeness_pct: Decimal | None = None
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ToxicityAssessment:
    """Résultat d'une méthode sur une clause, avec sa traçabilité."""

    clause_id: int
    source: AssessmentSource
    toxicity_type: ToxicityType
    level: ToxicityLevel
    justification: str
    model: str = ""
    prompt_version: str = ""
    cited_sources: tuple[str, ...] = ()
    is_gold: bool = False
    annotator: str | None = None
    created_at: datetime | None = None


@dataclass(frozen=True)
class LegalReference:
    """Article de loi (texte exact du PDF) ou valeur de référence sourcée."""

    kind: str
    name: str
    source_url: str | None = None
    text: str | None = None
    value: Decimal | None = None
    unit: str | None = None
    valid_from: date | None = None
    valid_to: date | None = None
    ref_id: int | None = None


@dataclass(frozen=True)
class QualityCheck:
    """Contrôle qualité sur un document, une clause ou un contrat."""

    entity: str
    entity_id: int
    dimension: str
    rule: str
    severity: str
    message: str
    created_at: datetime | None = None
