"""Tests PostgreSQL du contrôle du jeu de données (groupes) et de la relecture."""

import pytest
from sqlalchemy import Engine

from etics.application.dto import IngestedDocument
from etics.domain.entities import Clause, Contract, Document, ToxicityAssessment
from etics.domain.value_objects import (
    AssessmentSource,
    LabelDataset,
    ToxicityLevel,
    ToxicityType,
)
from etics.infrastructure.persistence.dataset_repository import (
    PostgresDatasetRepository,
    PostgresReviewQueries,
)
from etics.infrastructure.persistence.ingestion_repository import PostgresIngestionRepository
from etics.infrastructure.persistence.other_repositories import PostgresToxicityRepository

pytestmark = pytest.mark.integration


def ingest(engine: Engine, index: int, label: LabelDataset) -> int:
    document = Document(
        sha256=f"{index:064d}", filename=f"c{index}.txt", file_format="txt",
        text_clean="mot " * index, label_dataset=label,
    )  # fmt: skip
    ingested = IngestedDocument(document, (Clause(1, f"clause {index}"),), Contract())
    return PostgresIngestionRepository(engine).save(ingested)


def assessment(clause_id: int, level: int, *, gold: bool = False) -> ToxicityAssessment:
    return ToxicityAssessment(
        clause_id=clause_id,
        source=AssessmentSource.ANNOTATION if gold else AssessmentSource.RULES,
        toxicity_type=ToxicityType.LEGALLY_TOXIC,
        level=ToxicityLevel(level),
        justification="x",
        is_gold=gold,
    )


def test_documents_texts_and_group_ids_round_trip(engine: Engine) -> None:
    first = ingest(engine, 1, LabelDataset.TOXIC)
    second = ingest(engine, 2, LabelDataset.NON_TOXIC)
    repository = PostgresDatasetRepository(engine)

    repository.assign_groups({first: "g1", second: "g1"})
    repository.assign_groups({second: None})

    documents = {d.document_id: d for d in repository.list_documents()}
    assert documents[first].group_id == "g1"
    assert documents[second].group_id is None
    assert documents[first].label is LabelDataset.TOXIC
    assert {t.document_id: t.text for t in repository.list_texts()}[second] == "mot mot "


def test_flagged_clauses_exclude_healthy_and_already_reviewed_clauses(engine: Engine) -> None:
    document_id = ingest(engine, 1, LabelDataset.TOXIC)
    other_id = ingest(engine, 2, LabelDataset.TOXIC)
    toxicity = PostgresToxicityRepository(engine)
    with engine.connect() as connection:
        rows = connection.exec_driver_sql("SELECT clause_id, document_id FROM clause").all()
    by_document = {doc: clause for clause, doc in rows}
    toxicity.save([assessment(by_document[document_id], 70)])
    toxicity.save([assessment(by_document[other_id], 70)])
    toxicity.save([assessment(by_document[other_id], 10, gold=True)])

    flagged = PostgresReviewQueries(engine).flagged_clauses()

    assert [c.clause_id for c in flagged] == [by_document[document_id]]
