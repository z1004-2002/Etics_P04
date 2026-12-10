"""Lectures et écritures PostgreSQL pour le découpage, l'entraînement et la détection."""

from collections import defaultdict
from collections.abc import Mapping
from typing import Any

from sqlalchemy import Engine, text

from etics.application.dto import DetectionDocument, TrainingSample
from etics.domain.entities import Clause, Contract
from etics.domain.services.splitting import SplitItem
from etics.domain.value_objects import AssessmentSource, LabelDataset, Split
from etics.infrastructure.persistence import mapping

_LABELED = text(
    """
    SELECT document_id, label_dataset, group_id FROM document
    WHERE label_dataset IS NOT NULL ORDER BY document_id
    """
)
_UNLABELED = text("SELECT COUNT(*) FROM document WHERE label_dataset IS NULL")
_ASSIGN = text("UPDATE document SET split = :split WHERE document_id = :document_id")
_DOCUMENTS = text(
    """
    SELECT document_id, filename, label_dataset, group_id FROM document
    WHERE split = :split ORDER BY document_id
    """
)
_CLAUSES = text(
    """
    SELECT c.* FROM clause c JOIN document d ON d.document_id = c.document_id
    WHERE d.split = :split ORDER BY c.document_id, c.position
    """
)
_CONTRACTS = text(
    """
    SELECT k.* FROM contrat k JOIN document d ON d.document_id = k.document_id
    WHERE d.split = :split
    """
)
_DOCUMENT_BY_ID = text(
    """
    SELECT document_id, filename, label_dataset, group_id FROM document
    WHERE document_id = :document_id
    """
)
_CLAUSES_BY_DOCUMENT = text(
    "SELECT * FROM clause WHERE document_id = :document_id ORDER BY position"
)
_CONTRACT_BY_DOCUMENT = text("SELECT * FROM contrat WHERE document_id = :document_id")
_OUTSIDE_TRAIN = text(
    """
    SELECT c.text FROM clause c JOIN document d ON d.document_id = c.document_id
    WHERE d.split IN ('dev', 'test')
    """
)
_SCORED_DOCUMENTS = text(
    """
    SELECT c.document_id
    FROM clause c
    JOIN document d ON d.document_id = c.document_id
    LEFT JOIN toxicite t ON t.clause_id = c.clause_id
        AND t.source = :source AND t.modele = :modele AND t.prompt_version = :prompt_version
    WHERE d.split = :split
    GROUP BY c.document_id
    HAVING COUNT(*) = COUNT(t.clause_id)
    """
)


class PostgresSplitRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def list_labeled(self) -> list[SplitItem]:
        with self._engine.connect() as connection:
            rows = connection.execute(_LABELED).mappings().all()
        return [
            SplitItem(r["document_id"], LabelDataset(r["label_dataset"]), r["group_id"])
            for r in rows
        ]

    def count_unlabeled(self) -> int:
        with self._engine.connect() as connection:
            return int(connection.execute(_UNLABELED).scalar_one())

    def assign(self, assignment: Mapping[int, Split]) -> None:
        rows = [{"document_id": doc_id, "split": s.value} for doc_id, s in assignment.items()]
        with self._engine.begin() as connection:
            connection.execute(_ASSIGN, rows)


class PostgresDetectionRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def documents_in_split(self, split: Split) -> list[DetectionDocument]:
        return [
            DetectionDocument(
                document_id=row["document_id"],
                filename=row["filename"],
                label_dataset=_label(row["label_dataset"]),
                clauses=clauses,
                contract=contract,
            )
            for row, clauses, contract in self._load(split)
        ]

    def document_by_id(self, document_id: int) -> DetectionDocument | None:
        params = {"document_id": document_id}
        with self._engine.connect() as connection:
            row = connection.execute(_DOCUMENT_BY_ID, params).mappings().first()
            if row is None:
                return None
            clause_rows = connection.execute(_CLAUSES_BY_DOCUMENT, params).mappings().all()
            contract_row = connection.execute(_CONTRACT_BY_DOCUMENT, params).mappings().first()
        clauses = tuple(mapping.clause_from_row(dict(r)) for r in clause_rows)
        contract = mapping.contract_from_row(dict(contract_row)) if contract_row else None
        return DetectionDocument(
            document_id=row["document_id"],
            filename=row["filename"],
            label_dataset=_label(row["label_dataset"]),
            clauses=clauses,
            contract=contract,
        )

    def training_samples(self) -> list[TrainingSample]:
        return [
            TrainingSample(
                document_id=row["document_id"],
                group_id=row["group_id"],
                label_dataset=LabelDataset(row["label_dataset"]),
                clauses=clauses,
            )
            for row, clauses, _ in self._load(Split.TRAIN)
            if row["label_dataset"] is not None and clauses
        ]

    def clause_texts_outside_train(self) -> list[str]:
        with self._engine.connect() as connection:
            return [str(value) for value in connection.execute(_OUTSIDE_TRAIN).scalars()]

    def scored_document_ids(
        self, split: Split, source: AssessmentSource, model: str, prompt_version: str
    ) -> set[int]:
        params = {
            "split": split.value,
            "source": source.value,
            "modele": model,
            "prompt_version": prompt_version,
        }
        with self._engine.connect() as connection:
            rows = connection.execute(_SCORED_DOCUMENTS, params).scalars().all()
        return {int(value) for value in rows}

    def _load(
        self, split: Split
    ) -> list[tuple[dict[str, Any], tuple[Clause, ...], Contract | None]]:
        params = {"split": split.value}
        with self._engine.connect() as connection:
            documents = [dict(r) for r in connection.execute(_DOCUMENTS, params).mappings()]
            clause_rows = connection.execute(_CLAUSES, params).mappings().all()
            contract_rows = connection.execute(_CONTRACTS, params).mappings().all()
        clauses: dict[int, list[Clause]] = defaultdict(list)
        for clause_row in clause_rows:
            clauses[clause_row["document_id"]].append(mapping.clause_from_row(dict(clause_row)))
        contracts = {r["document_id"]: mapping.contract_from_row(dict(r)) for r in contract_rows}
        return [
            (d, tuple(clauses[d["document_id"]]), contracts.get(d["document_id"]))
            for d in documents
        ]


def _label(value: str | None) -> LabelDataset | None:
    return LabelDataset(value) if value else None
