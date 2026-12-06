"""Recalcul de `ratio_smic` pour chaque contrat, selon la valeur SMIC en vigueur à sa date."""

from dataclasses import dataclass

from etics.application.ports.contract_repository import ContractRepository
from etics.application.ports.repositories import LegalReferenceRepository
from etics.domain.services.reference_value_selection import SelectReferenceValue
from etics.domain.services.smic_ratio import SmicRatio


@dataclass(frozen=True)
class RecomputeReport:
    """`skipped` = contrat sans taux horaire ou date, ou sans valeur SMIC couvrant la date."""

    updated: int = 0
    skipped: int = 0


class RecomputeSmicRatios:
    """Ne devine jamais : sans valeur SMIC sourcée pour la date, `ratio_smic` reste `None`."""

    def __init__(
        self, *, contracts: ContractRepository, references: LegalReferenceRepository, name: str
    ) -> None:
        self._contracts = contracts
        self._references = references
        self._name = name

    def execute(self) -> RecomputeReport:
        values = self._references.list_values()
        selector = SelectReferenceValue()
        updated = skipped = 0
        for contract in self._contracts.list_with_hourly_rate():
            if contract.document_id is None:
                skipped += 1
                continue
            reference = None
            if contract.start_date is not None:
                reference = selector.select(values, name=self._name, as_of=contract.start_date)
            if reference is None or reference.value is None or contract.hourly_gross_rate is None:
                self._contracts.update_smic_ratio(contract.document_id, None)
                skipped += 1
                continue
            ratio = SmicRatio().compute(contract.hourly_gross_rate, reference.value)
            self._contracts.update_smic_ratio(contract.document_id, ratio)
            updated += 1
        return RecomputeReport(updated, skipped)
