"""Port de lecture/écriture du contrat pour le recalcul du ratio SMIC."""

from decimal import Decimal
from typing import Protocol

from etics.domain.entities import Contract


class ContractRepository(Protocol):
    def list_with_hourly_rate(self) -> list[Contract]:
        """Contrats dont le taux horaire brut est connu (seuls concernés par le ratio)."""
        ...

    def update_smic_ratio(self, document_id: int, ratio: Decimal | None) -> None: ...
