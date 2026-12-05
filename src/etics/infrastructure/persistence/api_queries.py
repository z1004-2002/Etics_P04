"""Lectures PostgreSQL de l'API (colonnes françaises → champs anglais, textes anonymisés)."""

from typing import Any

from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from etics.application.errors import ConfigurationError
from etics.application.read_models import (
    AssessmentView,
    ClauseView,
    ClauseWithAssessments,
    DocumentDetail,
    DocumentFilter,
    DocumentSummary,
    MethodVerdictRow,
)
from etics.infrastructure.persistence.document_queries import CONTRACT_QUERY, contract_fields
from etics.infrastructure.persistence.unconfigured import MESSAGE

_FILTER = """
    WHERE (CAST(:split AS TEXT) IS NULL OR d.split = :split)
      AND (CAST(:contract_type AS TEXT) IS NULL OR d.contract_type = :contract_type)
      AND (CAST(:origin AS TEXT) IS NULL OR d.origine = :origin)
"""
_LIST = text(
    f"""
    SELECT d.document_id, d.filename, d.contract_type, d.split, d.label_dataset, d.origine,
        (SELECT MAX(t.level_pct) FROM toxicite t JOIN clause c ON c.clause_id = t.clause_id
         WHERE c.document_id = d.document_id
           AND (CAST(:source AS TEXT) IS NULL OR t.source = :source)) AS max_level,
        k.completude_pct
    FROM document d LEFT JOIN contrat k ON k.document_id = d.document_id
    {_FILTER}
    ORDER BY d.document_id LIMIT :limit OFFSET :offset
    """
)
_COUNT = text(f"SELECT COUNT(*) FROM document d {_FILTER}")
_DOCUMENT = text(
    """
    SELECT document_id, filename, contract_type, origine, split, label_dataset, file_format,
        nb_pages
    FROM document WHERE document_id = :id
    """
)
_CLAUSES = text(
    """
    SELECT clause_id, position, title, text, type_clause FROM clause
    WHERE document_id = :id ORDER BY position
    """
)
_ASSESSMENTS = text(
    """
    SELECT t.clause_id, t.source, t.modele, t.prompt_version, t.toxicity_type, t.level_pct,
        t.justification, t.sources_citees, t.is_gold, t.annotateur
    FROM toxicite t JOIN clause c ON c.clause_id = t.clause_id
    WHERE c.document_id = :id AND (CAST(:source AS TEXT) IS NULL OR t.source = :source)
    ORDER BY t.clause_id, t.toxicite_id
    """
)
_VERDICTS = text(
    """
    SELECT t.source, t.modele, t.prompt_version, MAX(t.level_pct) AS max_level,
        AVG(t.level_pct) AS mean_level,
        COUNT(*) FILTER (WHERE t.toxicity_type <> 'saine') AS nb_flagged,
        COUNT(DISTINCT t.clause_id) AS nb_clauses
    FROM toxicite t JOIN clause c ON c.clause_id = t.clause_id
    WHERE c.document_id = :id AND t.source <> 'annotation'
    GROUP BY t.source, t.modele, t.prompt_version
    ORDER BY t.source, t.modele, t.prompt_version
    """
)
_DOCUMENT_EXISTS = text("SELECT 1 FROM document WHERE document_id = :id")
_CLAUSE_EXISTS = text("SELECT 1 FROM clause WHERE clause_id = :id")


class PostgresApiQueries:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def list_documents(
        self, filters: DocumentFilter, *, limit: int, offset: int
    ) -> tuple[list[DocumentSummary], int]:
        params: dict[str, Any] = {
            "split": filters.split,
            "contract_type": filters.contract_type,
            "origin": filters.origin,
        }
        with self._engine.connect() as connection:
            total = int(connection.execute(_COUNT, params).scalar_one())
            rows = connection.execute(
                _LIST, {**params, "source": filters.source, "limit": limit, "offset": offset}
            ).mappings()
            items = [
                DocumentSummary(
                    document_id=r["document_id"],
                    filename=r["filename"],
                    contract_type=r["contract_type"],
                    split=r["split"],
                    label_dataset=r["label_dataset"],
                    origin=r["origine"],
                    max_level=r["max_level"],
                    completeness_pct=_number(r["completude_pct"]),
                )
                for r in rows
            ]
        return items, total

    def get_document(self, document_id: int) -> DocumentDetail | None:
        params = {"id": document_id}
        with self._engine.connect() as connection:
            row = connection.execute(_DOCUMENT, params).mappings().first()
            if row is None:
                return None
            contract = connection.execute(CONTRACT_QUERY, params).mappings().first()
        return DocumentDetail(
            document_id=row["document_id"],
            filename=row["filename"],
            contract_type=row["contract_type"],
            origin=row["origine"],
            split=row["split"],
            label_dataset=row["label_dataset"],
            file_format=row["file_format"],
            nb_pages=row["nb_pages"],
            contract=contract_fields(dict(contract)) if contract else None,
        )

    def list_clauses(
        self, document_id: int, source: str | None
    ) -> list[ClauseWithAssessments] | None:
        params = {"id": document_id}
        with self._engine.connect() as connection:
            if connection.execute(_DOCUMENT_EXISTS, params).first() is None:
                return None
            clauses = connection.execute(_CLAUSES, params).mappings().all()
            assessments = connection.execute(_ASSESSMENTS, {**params, "source": source}).mappings()
            by_clause: dict[int, list[AssessmentView]] = {}
            for row in assessments:
                by_clause.setdefault(row["clause_id"], []).append(_assessment(row))
        return [
            ClauseWithAssessments(
                ClauseView(c["clause_id"], c["position"], c["text"], c["title"], c["type_clause"]),
                tuple(by_clause.get(c["clause_id"], ())),
            )
            for c in clauses
        ]

    def list_verdict_rows(self, document_id: int) -> list[MethodVerdictRow] | None:
        params = {"id": document_id}
        with self._engine.connect() as connection:
            if connection.execute(_DOCUMENT_EXISTS, params).first() is None:
                return None
            rows = connection.execute(_VERDICTS, params).mappings().all()
        return [
            MethodVerdictRow(
                source=r["source"],
                model=r["modele"],
                prompt_version=r["prompt_version"],
                max_level=r["max_level"],
                mean_level=float(r["mean_level"]),
                nb_flagged=r["nb_flagged"],
                nb_clauses=r["nb_clauses"],
            )
            for r in rows
        ]

    def clause_exists(self, clause_id: int) -> bool:
        with self._engine.connect() as connection:
            return connection.execute(_CLAUSE_EXISTS, {"id": clause_id}).first() is not None


def _assessment(row: Any) -> AssessmentView:
    return AssessmentView(
        source=row["source"],
        model=row["modele"],
        prompt_version=row["prompt_version"],
        toxicity_type=row["toxicity_type"],
        level=row["level_pct"],
        justification=row["justification"],
        cited_sources=tuple(row["sources_citees"]),
        is_gold=row["is_gold"],
        annotator=row["annotateur"],
    )


def _number(value: Any) -> float | None:
    return None if value is None else float(value)


class PostgresHealthProbe:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def database_status(self) -> str:
        try:
            with self._engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return "indisponible"
        return "ok"


class UnconfiguredApiQueries:
    """Substitut quand `DATABASE_URL` est absent : toute lecture échoue clairement."""

    def list_documents(
        self, filters: DocumentFilter, *, limit: int, offset: int
    ) -> tuple[list[DocumentSummary], int]:
        raise ConfigurationError(MESSAGE)

    def get_document(self, document_id: int) -> DocumentDetail | None:
        raise ConfigurationError(MESSAGE)

    def list_clauses(
        self, document_id: int, source: str | None
    ) -> list[ClauseWithAssessments] | None:
        raise ConfigurationError(MESSAGE)

    def list_verdict_rows(self, document_id: int) -> list[MethodVerdictRow] | None:
        raise ConfigurationError(MESSAGE)

    def clause_exists(self, clause_id: int) -> bool:
        raise ConfigurationError(MESSAGE)


class UnconfiguredHealthProbe:
    def database_status(self) -> str:
        return "non_configuree"
