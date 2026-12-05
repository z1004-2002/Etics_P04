"""Contrôle du jeu de données et relecture : lectures PostgreSQL et écriture de `group_id`."""

from collections.abc import Mapping

from sqlalchemy import Engine, text

from etics.application.dataset import DatasetDocument, DocumentText
from etics.application.review_sample import FlaggedClause
from etics.domain.value_objects import LabelDataset

_DOCUMENTS = text(
    """
    SELECT document_id, label_dataset, origine, contract_type, group_id, split,
           LENGTH(text_clean) AS text_length
    FROM document ORDER BY document_id
    """
)
_TEXTS = text("SELECT document_id, label_dataset, text_clean FROM document ORDER BY document_id")
_ASSIGN_GROUP = text("UPDATE document SET group_id = :group_id WHERE document_id = :document_id")
# Une ligne par clause : la méthode au niveau le plus élevé ; les clauses déjà relues sont exclues.
_FLAGGED = text(
    """
    SELECT DISTINCT ON (c.clause_id)
           c.clause_id, c.document_id, c.text, t.source, t.toxicity_type, t.level_pct,
           t.justification
    FROM clause c JOIN toxicite t ON t.clause_id = c.clause_id
    WHERE t.toxicity_type <> 'saine' AND t.source <> 'annotation'
      AND NOT EXISTS (
          SELECT 1 FROM toxicite g WHERE g.clause_id = c.clause_id AND g.is_gold
      )
    ORDER BY c.clause_id, t.level_pct DESC, t.source
    """
)


def _label(value: str | None) -> LabelDataset | None:
    return LabelDataset(value) if value else None


class PostgresDatasetRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def list_documents(self) -> list[DatasetDocument]:
        with self._engine.connect() as connection:
            rows = connection.execute(_DOCUMENTS).mappings().all()
        return [
            DatasetDocument(
                r["document_id"], _label(r["label_dataset"]), r["origine"], r["contract_type"],
                r["group_id"], r["split"], r["text_length"],
            )
            for r in rows
        ]  # fmt: skip

    def list_texts(self) -> list[DocumentText]:
        with self._engine.connect() as connection:
            rows = connection.execute(_TEXTS).mappings().all()
        return [
            DocumentText(r["document_id"], _label(r["label_dataset"]), r["text_clean"])
            for r in rows
        ]

    def assign_groups(self, groups: Mapping[int, str | None]) -> None:
        rows = [{"document_id": doc_id, "group_id": group} for doc_id, group in groups.items()]
        with self._engine.begin() as connection:
            connection.execute(_ASSIGN_GROUP, rows)


class PostgresReviewQueries:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def flagged_clauses(self) -> list[FlaggedClause]:
        with self._engine.connect() as connection:
            rows = connection.execute(_FLAGGED).mappings().all()
        return [
            FlaggedClause(
                r["clause_id"], r["document_id"], r["text"], r["source"], r["toxicity_type"],
                r["level_pct"], r["justification"],
            )
            for r in rows
        ]  # fmt: skip
