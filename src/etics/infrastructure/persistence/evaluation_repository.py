"""Lectures PostgreSQL pour l'évaluation, et chargement de l'entrepôt."""

import re
from pathlib import Path

from sqlalchemy import Engine, text

from etics.application.evaluation import (
    ClauseFlagStat,
    MethodKey,
    ScoredDocument,
    SplitMembership,
    WarehouseReport,
)
from etics.domain.value_objects import LabelDataset, Split

SQL_DIR = Path(__file__).resolve().parents[4] / "sql"
DWH_SCHEMA = "dwh"
DWH_TABLES = (
    "dim_document",
    "dim_employeur",
    "dim_clause",
    "dim_methode",
    "dim_toxicite",
    "dim_date",
    "fact_toxicite_clause",
    "fact_verdict_document",
    "fact_contrat",
)

_MEMBERSHIPS = text(
    """
    SELECT document_id, split, label_dataset, group_id FROM document
    WHERE split IS NOT NULL AND label_dataset IS NOT NULL ORDER BY document_id
    """
)
# Un score n'existe que si toutes les clauses du document ont été évaluées par la méthode ;
# les corrections humaines (`annotation`) ne sont pas une méthode à évaluer.
_SCORES = text(
    """
    SELECT d.document_id, d.label_dataset, d.origine, d.contract_type,
        t.source, t.modele, t.prompt_version, MAX(t.level_pct) AS score
    FROM document d
    JOIN clause c ON c.document_id = d.document_id
    JOIN toxicite t ON t.clause_id = c.clause_id
    WHERE d.split = :split AND d.label_dataset IS NOT NULL AND t.source <> 'annotation'
    GROUP BY d.document_id, d.label_dataset, d.origine, d.contract_type,
        t.source, t.modele, t.prompt_version
    HAVING COUNT(DISTINCT c.clause_id)
        = (SELECT COUNT(*) FROM clause c2 WHERE c2.document_id = d.document_id)
    ORDER BY d.document_id
    """
)
_FLAG_STATS = text(
    """
    SELECT t.source, t.modele, t.prompt_version, d.label_dataset, c.type_clause,
        COUNT(*) AS nb_clauses, COUNT(*) FILTER (WHERE t.toxicity_type <> 'saine') AS nb_flagged
    FROM document d
    JOIN clause c ON c.document_id = d.document_id
    JOIN toxicite t ON t.clause_id = c.clause_id
    WHERE d.split = :split AND d.label_dataset IS NOT NULL AND t.source <> 'annotation'
    GROUP BY t.source, t.modele, t.prompt_version, d.label_dataset, c.type_clause
    """
)


class PostgresEvaluationRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def memberships(self) -> list[SplitMembership]:
        with self._engine.connect() as connection:
            rows = connection.execute(_MEMBERSHIPS).mappings().all()
        return [
            SplitMembership(
                r["document_id"], Split(r["split"]), LabelDataset(r["label_dataset"]), r["group_id"]
            )
            for r in rows
        ]

    def scores(self, split: Split) -> list[ScoredDocument]:
        with self._engine.connect() as connection:
            rows = connection.execute(_SCORES, {"split": split.value}).mappings().all()
        return [
            ScoredDocument(
                document_id=r["document_id"],
                label_dataset=LabelDataset(r["label_dataset"]),
                method=MethodKey(r["source"], r["modele"], r["prompt_version"]),
                score=r["score"],
                origin=r["origine"],
                contract_type=r["contract_type"],
            )
            for r in rows
        ]

    def clause_flag_stats(self, split: Split) -> list[ClauseFlagStat]:
        with self._engine.connect() as connection:
            rows = connection.execute(_FLAG_STATS, {"split": split.value}).mappings().all()
        return [
            ClauseFlagStat(
                MethodKey(r["source"], r["modele"], r["prompt_version"]),
                LabelDataset(r["label_dataset"]),
                r["type_clause"],
                r["nb_clauses"],
                r["nb_flagged"],
            )
            for r in rows
        ]


class PostgresWarehouseLoader:
    """Applique `schema_dwh.sql` puis `etl_dwh.sql` ; rechargement complet, donc idempotent."""

    def __init__(self, engine: Engine, schema: str = DWH_SCHEMA, sql_dir: Path = SQL_DIR) -> None:
        self._engine = engine
        self._schema = schema
        self._sql_dir = sql_dir

    def load(self) -> WarehouseReport:
        with self._engine.begin() as connection:
            for name in ("schema_dwh.sql", "etl_dwh.sql"):
                connection.exec_driver_sql(self._script(name))
            counts = {
                table: int(
                    connection.exec_driver_sql(
                        f"SELECT count(*) FROM {self._schema}.{table}"
                    ).scalar_one()
                )
                for table in DWH_TABLES
            }
        return WarehouseReport(counts)

    def _script(self, name: str) -> str:
        """Les fichiers SQL écrivent `dwh` ; un autre nom (tests isolés) le remplace."""
        script = (self._sql_dir / name).read_text(encoding="utf-8")
        if self._schema == DWH_SCHEMA:
            return script
        return re.sub(rf"\b{DWH_SCHEMA}\b", self._schema, script)
