"""Lectures PostgreSQL de l'API (colonnes françaises → champs anglais, textes anonymisés)."""

from typing import Any

from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from etics.application.errors import ConfigurationError
from etics.application.read_models import (
    AssessmentView,
    ClauseView,
    ClauseWithAssessments,
    DisagreementRow,
    DocumentDetail,
    DocumentFilter,
    DocumentStats,
    DocumentSummary,
    MethodVerdictRow,
)
from etics.infrastructure.persistence.document_queries import CONTRACT_QUERY, contract_fields
from etics.infrastructure.persistence.unconfigured import MESSAGE

# Une clause est un désaccord si au moins deux méthodes (hors correction humaine) l'ont évaluée,
# et soit elles ne s'accordent pas sur le type de toxicité, soit l'écart de niveau est important.
_DISAGREEMENTS_AGG = """
    SELECT c.clause_id, c.document_id,
        (MAX(t.level_pct) - MIN(t.level_pct)) AS gap,
        COUNT(DISTINCT t.toxicity_type) AS nb_types,
        EXISTS(
            SELECT 1 FROM toxicite a WHERE a.clause_id = c.clause_id AND a.source = 'annotation'
        ) AS verified
    FROM clause c JOIN toxicite t ON t.clause_id = c.clause_id
    WHERE t.source <> 'annotation'
    GROUP BY c.clause_id, c.document_id
    HAVING COUNT(DISTINCT t.source) > 1
        AND (COUNT(DISTINCT t.toxicity_type) > 1 OR MAX(t.level_pct) - MIN(t.level_pct) >= :min_gap)
"""


def _disagreement_exists(alias: str) -> str:
    """Un document a un désaccord si une de ses clauses en a un (`_DISAGREEMENTS_AGG`)."""
    return (
        f"EXISTS (SELECT 1 FROM ({_DISAGREEMENTS_AGG}) agg "
        f"WHERE agg.document_id = {alias}.document_id)"
    )


_TOP_CLAUSE_JOIN = """
    LEFT JOIN LATERAL (
        SELECT t.level_pct, t.toxicity_type, t.source, t.justification
        FROM toxicite t JOIN clause c ON c.clause_id = t.clause_id
        WHERE c.document_id = d.document_id
          AND (CAST(:source AS TEXT) IS NULL OR t.source = :source)
        ORDER BY t.level_pct DESC LIMIT 1
    ) top ON TRUE
"""
_NB_TOXIC_SUBQUERY = """
    (SELECT COUNT(DISTINCT c.clause_id) FROM clause c JOIN toxicite t ON t.clause_id = c.clause_id
     WHERE c.document_id = d.document_id
       AND (CAST(:source AS TEXT) IS NULL OR t.source = :source)
       AND t.toxicity_type <> 'saine') AS nb_toxic_clauses
"""
_FILTER = f"""
    WHERE (CAST(:split AS TEXT) IS NULL OR d.split = :split)
      AND (CAST(:contract_type AS TEXT) IS NULL OR d.contract_type = :contract_type)
      AND (CAST(:origin AS TEXT) IS NULL OR d.origine = :origin)
      AND (CAST(:search AS TEXT) IS NULL OR d.filename ILIKE '%' || :search || '%')
      AND (CAST(:level_min AS INTEGER) IS NULL OR top.level_pct >= :level_min)
      AND (CAST(:level_max AS INTEGER) IS NULL OR top.level_pct <= :level_max)
      AND (CAST(:verdict_type AS TEXT) IS NULL OR top.toxicity_type = :verdict_type)
      AND (:disagreement_only = FALSE OR {_disagreement_exists("d")})
"""
_ORDER_BY = {
    ("max_level", "asc"): "top.level_pct ASC NULLS LAST, d.document_id",
    ("max_level", "desc"): "top.level_pct DESC NULLS LAST, d.document_id",
    (None, "asc"): "d.document_id",
    (None, "desc"): "d.document_id",
}


def _list_sql(sort: str | None, order: str) -> Any:
    order_by = _ORDER_BY.get((sort, order), "d.document_id")
    return text(
        f"""
        SELECT d.document_id, d.filename, d.contract_type, d.split, d.label_dataset, d.origine,
            top.level_pct AS max_level, top.toxicity_type AS verdict_type,
            top.source AS max_source, top.justification AS max_justification,
            k.completude_pct, {_NB_TOXIC_SUBQUERY}
        FROM document d
        LEFT JOIN contrat k ON k.document_id = d.document_id
        {_TOP_CLAUSE_JOIN}
        {_FILTER}
        ORDER BY {order_by} LIMIT :limit OFFSET :offset
        """
    )


_COUNT = text(f"SELECT COUNT(*) FROM document d {_TOP_CLAUSE_JOIN} {_FILTER}")
_STATS = text(
    f"""
    SELECT
        (SELECT COUNT(*) FROM document) AS total_documents,
        (SELECT COUNT(*) FROM clause c WHERE NOT EXISTS (
            SELECT 1 FROM toxicite t WHERE t.clause_id = c.clause_id AND t.source = 'annotation'
        )) AS unverified_clauses,
        (SELECT COUNT(*) FROM document d WHERE d.label_dataset IS NOT NULL AND EXISTS (
            SELECT 1 FROM toxicite t JOIN clause c ON c.clause_id = t.clause_id
            WHERE c.document_id = d.document_id
            GROUP BY c.document_id
            HAVING (MAX(t.level_pct) >= :threshold) IS DISTINCT FROM (d.label_dataset = 'toxique')
        )) AS verdict_mismatch,
        (SELECT COUNT(*) FROM ({_DISAGREEMENTS_AGG}) disagreeing_clauses) AS disagreement_clauses
    """
)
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

_DISAGREEMENTS_COUNT = text(
    f"""
    SELECT COUNT(*) FROM ({_DISAGREEMENTS_AGG}) agg
    WHERE (:unverified_only = FALSE OR agg.verified = FALSE)
    """
)
_DISAGREEMENTS_LIST = text(
    f"""
    WITH agg AS ({_DISAGREEMENTS_AGG})
    SELECT agg.clause_id, agg.document_id, agg.gap, agg.nb_types, agg.verified,
        d.filename, c.title AS clause_title, c.text AS clause_text
    FROM agg
    JOIN document d ON d.document_id = agg.document_id
    JOIN clause c ON c.clause_id = agg.clause_id
    WHERE (:unverified_only = FALSE OR agg.verified = FALSE)
    ORDER BY agg.verified ASC, agg.gap DESC, agg.clause_id
    LIMIT :limit OFFSET :offset
    """
)
_DISAGREEMENT_LEVELS = text(
    """
    SELECT clause_id, source, modele, prompt_version, level_pct
    FROM toxicite WHERE clause_id = ANY(:clause_ids) AND source <> 'annotation'
    """
)


class PostgresApiQueries:
    def __init__(
        self, engine: Engine, *, verdict_threshold: int = 50, disagreement_min_gap: int = 20
    ) -> None:
        self._engine = engine
        self._verdict_threshold = verdict_threshold
        self._disagreement_min_gap = disagreement_min_gap

    def list_documents(
        self, filters: DocumentFilter, *, limit: int, offset: int
    ) -> tuple[list[DocumentSummary], int]:
        params: dict[str, Any] = {
            "split": filters.split,
            "contract_type": filters.contract_type,
            "origin": filters.origin,
            "search": filters.search,
            "level_min": filters.level_min,
            "level_max": filters.level_max,
            "verdict_type": filters.verdict_type,
            "disagreement_only": filters.disagreement_only,
            "min_gap": self._disagreement_min_gap,
            "source": filters.source,
        }
        with self._engine.connect() as connection:
            total = int(connection.execute(_COUNT, params).scalar_one())
            rows = connection.execute(
                _list_sql(filters.sort, filters.order),
                {**params, "limit": limit, "offset": offset},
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
                    verdict_type=r["verdict_type"],
                    nb_toxic_clauses=r["nb_toxic_clauses"],
                    max_source=r["max_source"],
                    max_justification=r["max_justification"],
                )
                for r in rows
            ]
        return items, total

    def document_stats(self) -> DocumentStats:
        params = {"threshold": self._verdict_threshold, "min_gap": self._disagreement_min_gap}
        with self._engine.connect() as connection:
            row = connection.execute(_STATS, params).mappings().one()
        return DocumentStats(
            total_documents=row["total_documents"],
            unverified_clauses=row["unverified_clauses"],
            verdict_mismatch=row["verdict_mismatch"],
            disagreement_clauses=row["disagreement_clauses"],
        )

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

    def list_disagreements(
        self, *, unverified_only: bool, min_gap: int, limit: int, offset: int
    ) -> tuple[list[DisagreementRow], int]:
        with self._engine.connect() as connection:
            total = int(
                connection.execute(
                    _DISAGREEMENTS_COUNT,
                    {"min_gap": min_gap, "unverified_only": unverified_only},
                ).scalar_one()
            )
            rows = (
                connection.execute(
                    _DISAGREEMENTS_LIST,
                    {
                        "min_gap": min_gap,
                        "unverified_only": unverified_only,
                        "limit": limit,
                        "offset": offset,
                    },
                )
                .mappings()
                .all()
            )
            clause_ids = [r["clause_id"] for r in rows]
            levels = (
                connection.execute(_DISAGREEMENT_LEVELS, {"clause_ids": clause_ids})
                .mappings()
                .all()
                if clause_ids
                else []
            )
        by_clause: dict[int, dict[str, int]] = {}
        for level_row in levels:
            key = f"{level_row['source']}/{level_row['modele']}/{level_row['prompt_version']}"
            by_clause.setdefault(level_row["clause_id"], {})[key] = level_row["level_pct"]
        return [
            DisagreementRow(
                clause_id=r["clause_id"],
                document_id=r["document_id"],
                filename=r["filename"],
                clause_title=r["clause_title"],
                clause_text=r["clause_text"],
                levels=by_clause.get(r["clause_id"], {}),
                gap=r["gap"],
                nb_types=r["nb_types"],
                verified=r["verified"],
            )
            for r in rows
        ], total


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

    def document_stats(self) -> DocumentStats:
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

    def list_disagreements(
        self, *, unverified_only: bool, min_gap: int, limit: int, offset: int
    ) -> tuple[list[DisagreementRow], int]:
        raise ConfigurationError(MESSAGE)


class UnconfiguredHealthProbe:
    def database_status(self) -> str:
        return "non_configuree"
