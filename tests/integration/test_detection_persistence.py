"""Tests PostgreSQL du découpage, de la relecture par split et de l'écriture des détections."""

import pytest
from sqlalchemy import Engine, text

from etics.application.dto import IngestedDocument
from etics.domain.entities import Clause, Contract, Document, ToxicityAssessment
from etics.domain.services.splitting import SplitRatios, assign_splits
from etics.domain.value_objects import (
    AssessmentSource,
    LabelDataset,
    Split,
    ToxicityLevel,
    ToxicityType,
)
from etics.infrastructure.persistence.detection_repository import (
    PostgresDetectionRepository,
    PostgresSplitRepository,
)
from etics.infrastructure.persistence.ingestion_repository import PostgresIngestionRepository
from etics.infrastructure.persistence.other_repositories import PostgresToxicityRepository

pytestmark = pytest.mark.integration


def ingest(engine: Engine, index: int, label: LabelDataset | None) -> int:
    document = Document(
        sha256=f"{index:064d}",
        filename=f"c{index}.txt",
        file_format="txt",
        text_clean="texte",
        label_dataset=label,
    )
    clauses = (Clause(1, f"clause {index}.1"), Clause(2, f"clause {index}.2"))
    contract = Contract(trial_period_days=90)
    return PostgresIngestionRepository(engine).save(IngestedDocument(document, clauses, contract))


def test_split_is_stored_and_documents_are_read_back_by_split(engine: Engine) -> None:
    ids = [
        ingest(engine, i, LabelDataset.TOXIC if i % 2 else LabelDataset.NON_TOXIC)
        for i in range(1, 21)
    ]
    unlabeled = ingest(engine, 99, None)
    splits = PostgresSplitRepository(engine)

    items = splits.list_labeled()
    splits.assign(assign_splits(items, SplitRatios(80, 10, 10), seed=42))

    assert {item.document_id for item in items} == set(ids)
    assert splits.count_unlabeled() == 1
    detection = PostgresDetectionRepository(engine)
    train = detection.documents_in_split(Split.TRAIN)
    assert len(train) == 16
    assert all(len(d.clauses) == 2 and d.contract is not None for d in train)
    assert train[0].contract is not None
    assert train[0].contract.trial_period_days == 90
    assert unlabeled not in {d.document_id for d in train}


def test_training_samples_only_come_from_the_train_split(engine: Engine) -> None:
    for i in range(1, 21):
        ingest(engine, i, LabelDataset.TOXIC if i % 2 else LabelDataset.NON_TOXIC)
    splits = PostgresSplitRepository(engine)
    splits.assign(assign_splits(splits.list_labeled(), SplitRatios(80, 10, 10), seed=42))
    detection = PostgresDetectionRepository(engine)

    sample_ids = {s.document_id for s in detection.training_samples()}

    held_out = {
        d.document_id for s in (Split.DEV, Split.TEST) for d in detection.documents_in_split(s)
    }
    assert sample_ids.isdisjoint(held_out)
    assert len(detection.clause_texts_outside_train()) == 2 * len(held_out)


def test_assessments_are_written_once_per_clause_source_model_and_version(
    engine: Engine,
) -> None:
    document_id = ingest(engine, 1, LabelDataset.TOXIC)
    PostgresSplitRepository(engine).assign({document_id: Split.DEV})
    clause = PostgresDetectionRepository(engine).documents_in_split(Split.DEV)[0].clauses[0]
    assert clause.clause_id is not None
    assessment = ToxicityAssessment(
        clause_id=clause.clause_id,
        source=AssessmentSource.RULES,
        toxicity_type=ToxicityType.LEGALLY_TOXIC,
        level=ToxicityLevel(80),
        justification="Règle.",
    )
    repository = PostgresToxicityRepository(engine)

    repository.save([assessment])
    repository.save([assessment])

    with engine.connect() as connection:
        total = connection.execute(text("SELECT count(*) FROM toxicite")).scalar_one()
    assert total == 1
