"""Contrôles qualité d'un contrat extrait (complétude, plages, citations, mentions obligatoires)."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from etics.application.dto import (
    AnonymizedDocument,
    ContractExtraction,
    QualityFinding,
    QualityReport,
)
from etics.application.extraction_validation import (
    MAX_PERCENT,
    MAX_WEEKLY_HOURS,
    normalize_whitespace,
)
from etics.domain.entities import Contract
from etics.domain.value_objects import ChiffrageStatus, ContractType

BLOCKING = "bloquant"
WARNING = "avertissement"
_UNPRICED = (
    ChiffrageStatus.UNSPECIFIED,
    ChiffrageStatus.REFERS_TO_AGREEMENT,
    ChiffrageStatus.NOT_CONVERTIBLE,
)
_PERCENT_SCALE = Decimal("0.01")


@dataclass(frozen=True)
class QualityConfig:
    """Champs suivis et mentions obligatoires, issus de `config/quality.yaml` (jamais en dur)."""

    tracked_fields: tuple[str, ...]
    mandatory_mentions: Mapping[ContractType, tuple[str, ...]]


class ComputeQuality:
    """Produit les constats qualité et le taux de complétude ; ne charge ni ne rejette rien."""

    def __init__(self, *, config: QualityConfig) -> None:
        self._config = config

    def execute(
        self, document: AnonymizedDocument, extraction: ContractExtraction
    ) -> QualityReport:
        contract = extraction.contract
        findings = [
            *self._missing_fields(contract),
            *self._missing_mentions(contract, extraction.contract_type),
            *_out_of_range(contract),
            *_unfound_citations(contract, document.text),
            *_unpriced_salary(contract),
        ]
        missing = tuple(n for n in self._config.tracked_fields if getattr(contract, n) is None)
        return QualityReport(
            tuple(findings), self._completeness(contract), self._config.tracked_fields, missing
        )

    def _missing_fields(self, contract: Contract) -> list[QualityFinding]:
        return [
            QualityFinding("completude", "champ_manquant", WARNING, f"{name} non renseigné")
            for name in self._config.tracked_fields
            if getattr(contract, name) is None
        ]

    def _missing_mentions(
        self, contract: Contract, contract_type: ContractType | None
    ) -> list[QualityFinding]:
        if contract_type is None:
            return [QualityFinding("completude", "type_contrat_absent", WARNING, "type inconnu")]
        required = self._config.mandatory_mentions.get(contract_type, ())
        return [
            QualityFinding(
                "completude",
                "mention_obligatoire_absente",
                WARNING,
                f"{name} est obligatoire pour un {contract_type.value}",
            )
            for name in required
            if getattr(contract, name) is None
        ]

    def _completeness(self, contract: Contract) -> Decimal | None:
        tracked = self._config.tracked_fields
        if not tracked:
            return None
        filled = sum(getattr(contract, name) is not None for name in tracked)
        return (Decimal(filled) * MAX_PERCENT / len(tracked)).quantize(_PERCENT_SCALE)


def _out_of_range(contract: Contract) -> list[QualityFinding]:
    monthly = contract.monthly_gross_full_time
    checks: Sequence[tuple[str, bool]] = (
        ("weekly_hours", _outside(contract.weekly_hours, 0, MAX_WEEKLY_HOURS, low_open=True)),
        ("paid_leave_days", _outside(contract.paid_leave_days, 0, None)),
        ("trial_period_days", _outside(contract.trial_period_days, 0, None)),
        ("notice_days", _outside(contract.notice_days, 0, None)),
        ("variable_pay_pct", _outside(contract.variable_pay_pct, 0, MAX_PERCENT)),
        ("hourly_gross_rate", _outside(contract.hourly_gross_rate, 0, None, low_open=True)),
        ("monthly_gross_full_time", _outside(monthly, 0, None, low_open=True)),
        ("end_date", _ends_before_start(contract.start_date, contract.end_date)),
    )
    return [
        QualityFinding("validite", "valeur_hors_plage", BLOCKING, f"{name} hors plage")
        for name, invalid in checks
        if invalid
    ]


def _outside(
    value: Decimal | int | None, low: int, high: int | None, *, low_open: bool = False
) -> bool:
    if value is None:
        return False
    too_low = value <= low if low_open else value < low
    return too_low or (high is not None and value > high)


def _ends_before_start(start: date | None, end: date | None) -> bool:
    return start is not None and end is not None and end < start


def _unfound_citations(contract: Contract, text: str) -> list[QualityFinding]:
    normalized = normalize_whitespace(text)
    citations = contract.details.get("citations", {})
    return [
        QualityFinding("tracabilite", "citation_introuvable", BLOCKING, f"citation de {name}")
        for name, citation in citations.items()
        if normalize_whitespace(citation["quote"]) not in normalized
    ]


def _unpriced_salary(contract: Contract) -> list[QualityFinding]:
    if contract.chiffrage_status not in _UNPRICED:
        return []
    status = contract.chiffrage_status.value if contract.chiffrage_status else ""
    return [QualityFinding("exactitude", "salaire_non_chiffre", WARNING, f"statut : {status}")]
