"""Lectures PostgreSQL des documents analysés (colonnes françaises → clés anglaises)."""

from typing import Any

from sqlalchemy import Engine, text

from etics.application.errors import ConfigurationError
from etics.application.read_models import ClauseView, DocumentContext, DocumentRef
from etics.infrastructure.persistence.unconfigured import MESSAGE

_LIST = text(
    """
    SELECT d.document_id, d.filename, COUNT(c.clause_id) AS nb_clauses
    FROM document d LEFT JOIN clause c ON c.document_id = d.document_id
    GROUP BY d.document_id, d.filename
    ORDER BY d.document_id DESC
    LIMIT :limit
    """
)
_DOCUMENT = text("SELECT document_id, filename FROM document WHERE document_id = :id")
_CLAUSES = text(
    """
    SELECT clause_id, position, title, text, type_clause
    FROM clause WHERE document_id = :id ORDER BY position
    """
)
CONTRACT_QUERY = text(
    """
    SELECT employeur_nom, intitule_poste, date_debut, date_fin, essai_duree_jours,
        preavis_jours, duree_hebdo_h, forfait_jours, jours_conges, brut_ou_net,
        salaire_base_brut_mensuel_tp, taux_horaire_brut, part_variable_pct, ratio_smic,
        statut_chiffrage, completude_pct, details
    FROM contrat WHERE document_id = :id
    """
)

_CONTRACT_KEYS = {
    "employeur_nom": "employer_name",
    "intitule_poste": "job_title",
    "date_debut": "start_date",
    "date_fin": "end_date",
    "essai_duree_jours": "trial_period_days",
    "preavis_jours": "notice_days",
    "duree_hebdo_h": "weekly_hours",
    "forfait_jours": "day_package",
    "jours_conges": "paid_leave_days",
    "brut_ou_net": "gross_or_net",
    "salaire_base_brut_mensuel_tp": "monthly_gross_full_time",
    "taux_horaire_brut": "hourly_gross_rate",
    "part_variable_pct": "variable_pay_pct",
    "ratio_smic": "smic_ratio",
    "statut_chiffrage": "chiffrage_status",
    "completude_pct": "completeness_pct",
    "details": "details",
}


def contract_fields(row: dict[str, Any]) -> dict[str, Any]:
    """Valeurs JSON-compatibles : décimaux et dates deviennent des nombres et du texte."""
    fields: dict[str, Any] = {}
    for column, key in _CONTRACT_KEYS.items():
        value = row[column]
        if hasattr(value, "isoformat"):
            value = value.isoformat()
        elif hasattr(value, "as_tuple"):
            value = float(value)
        fields[key] = value
    return fields


class PostgresDocumentQueries:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def list_documents(self, *, limit: int) -> list[DocumentRef]:
        with self._engine.connect() as connection:
            rows = connection.execute(_LIST, {"limit": limit}).mappings().all()
        return [DocumentRef(r["document_id"], r["filename"], r["nb_clauses"]) for r in rows]

    def get_context(self, document_id: int) -> DocumentContext | None:
        params = {"id": document_id}
        with self._engine.connect() as connection:
            document = connection.execute(_DOCUMENT, params).mappings().first()
            if document is None:
                return None
            clauses = connection.execute(_CLAUSES, params).mappings().all()
            contract = connection.execute(CONTRACT_QUERY, params).mappings().first()
        return DocumentContext(
            document_id=document["document_id"],
            filename=document["filename"],
            contract=contract_fields(dict(contract)) if contract else None,
            clauses=tuple(
                ClauseView(c["clause_id"], c["position"], c["text"], c["title"], c["type_clause"])
                for c in clauses
            ),
        )


class UnconfiguredDocumentQueries:
    """Substitut quand `DATABASE_URL` est absent : toute lecture échoue clairement."""

    def list_documents(self, *, limit: int) -> list[DocumentRef]:
        raise ConfigurationError(MESSAGE)

    def get_context(self, document_id: int) -> DocumentContext | None:
        raise ConfigurationError(MESSAGE)
