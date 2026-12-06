"""Dépôts de toxicité, de référentiel juridique et de contrôles qualité."""

from collections.abc import Sequence

from sqlalchemy import Engine, text

from etics.domain.entities import LegalReference, QualityCheck, ToxicityAssessment
from etics.infrastructure.persistence import mapping

_INSERT_ASSESSMENT = text(
    """
    INSERT INTO toxicite (clause_id, source, modele, prompt_version, toxicity_type, level_pct,
        justification, sources_citees, is_gold, annotateur, date)
    VALUES (:clause_id, :source, :modele, :prompt_version, :toxicity_type, :level_pct,
        :justification, CAST(:sources_citees AS jsonb), :is_gold, :annotateur,
        COALESCE(:date, now()))
    ON CONFLICT (clause_id, source, modele, prompt_version) DO NOTHING
    """
)
_LIST_ASSESSMENTS = text("SELECT * FROM toxicite WHERE clause_id = :clause_id ORDER BY toxicite_id")
_INSERT_REFERENCE = text(
    """
    INSERT INTO reference_juridique (type, nom, texte, valeur, unite, date_debut, date_fin,
        source_url)
    VALUES (:type, :nom, :texte, :valeur, :unite, :date_debut, :date_fin, :source_url)
    ON CONFLICT (type, nom, date_debut) DO NOTHING
    """
)
_LIST_REFERENCES = text(
    "SELECT * FROM reference_juridique WHERE type = :type ORDER BY nom, date_debut"
)
_INSERT_CHECK = text(
    """
    INSERT INTO controle_qualite (entite, entite_id, dimension, regle, severite, message, date)
    VALUES (:entite, :entite_id, :dimension, :regle, :severite, :message, COALESCE(:date, now()))
    """
)


class PostgresToxicityRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def save(self, assessments: Sequence[ToxicityAssessment]) -> None:
        """Un résultat existant (même clause, source, modèle, version) n'est jamais écrasé."""
        if not assessments:
            return
        with self._engine.begin() as connection:
            rows = [mapping.assessment_params(a) for a in assessments]
            connection.execute(_INSERT_ASSESSMENT, rows)

    def list_for_clause(self, clause_id: int) -> list[ToxicityAssessment]:
        with self._engine.connect() as connection:
            rows = connection.execute(_LIST_ASSESSMENTS, {"clause_id": clause_id}).mappings().all()
        return [mapping.assessment_from_row(dict(row)) for row in rows]


class PostgresLegalReferenceRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def upsert(self, references: Sequence[LegalReference]) -> int:
        """Renvoie le nombre de références réellement insérées (les existantes sont ignorées)."""
        inserted = 0
        with self._engine.begin() as connection:
            for reference in references:
                result = connection.execute(_INSERT_REFERENCE, mapping.reference_params(reference))
                inserted += result.rowcount
        return inserted

    def list_values(self) -> list[LegalReference]:
        return self._list("valeur")

    def list_articles(self) -> list[LegalReference]:
        return self._list("article")

    def _list(self, kind: str) -> list[LegalReference]:
        with self._engine.connect() as connection:
            rows = connection.execute(_LIST_REFERENCES, {"type": kind}).mappings().all()
        return [mapping.reference_from_row(dict(row)) for row in rows]


class PostgresQualityCheckRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def add(self, checks: Sequence[QualityCheck]) -> None:
        if not checks:
            return
        with self._engine.begin() as connection:
            connection.execute(_INSERT_CHECK, [mapping.check_params(c) for c in checks])
