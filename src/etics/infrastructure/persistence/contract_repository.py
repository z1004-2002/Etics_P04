"""Dépôt du contrat pour le recalcul de `ratio_smic` (M14)."""

from decimal import Decimal

from sqlalchemy import Engine, text

from etics.domain.entities import Contract
from etics.infrastructure.persistence import mapping

_LIST_WITH_RATE = text("SELECT * FROM contrat WHERE taux_horaire_brut IS NOT NULL")
_UPDATE_RATIO = text("UPDATE contrat SET ratio_smic = :ratio WHERE document_id = :document_id")


class PostgresContractRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def list_with_hourly_rate(self) -> list[Contract]:
        with self._engine.connect() as connection:
            rows = connection.execute(_LIST_WITH_RATE).mappings().all()
        return [mapping.contract_from_row(dict(row)) for row in rows]

    def update_smic_ratio(self, document_id: int, ratio: Decimal | None) -> None:
        with self._engine.begin() as connection:
            connection.execute(_UPDATE_RATIO, {"document_id": document_id, "ratio": ratio})
