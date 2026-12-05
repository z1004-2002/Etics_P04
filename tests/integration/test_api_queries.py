"""Lectures PostgreSQL de l'API sur un schéma temporaire."""

import pytest
from sqlalchemy import Engine

from etics.application.read_models import DocumentFilter
from etics.application.use_cases.review_clause import ReviewClause
from etics.domain.entities import ToxicityAssessment
from etics.domain.value_objects import (
    AssessmentSource,
    LabelDataset,
    Split,
    ToxicityLevel,
    ToxicityType,
)
from etics.infrastructure.persistence.api_queries import PostgresApiQueries, PostgresHealthProbe
from etics.infrastructure.persistence.detection_repository import (
    PostgresDetectionRepository,
    PostgresSplitRepository,
)
from etics.infrastructure.persistence.other_repositories import PostgresToxicityRepository
from etics.infrastructure.system_clock import SystemClock
from tests.integration.test_detection_persistence import ingest

pytestmark = pytest.mark.integration


def test_documents_are_listed_with_filters_pagination_and_max_level(engine: Engine) -> None:
    first = ingest(engine, 1, LabelDataset.TOXIC)
    ingest(engine, 2, LabelDataset.NON_TOXIC)
    PostgresSplitRepository(engine).assign({first: Split.DEV})
    clause = PostgresDetectionRepository(engine).documents_in_split(Split.DEV)[0].clauses[0]
    assert clause.clause_id is not None
    PostgresToxicityRepository(engine).save(
        [
            ToxicityAssessment(
                clause.clause_id,
                AssessmentSource.RULES,
                ToxicityType.LEGALLY_TOXIC,
                ToxicityLevel(80),
                "Règle.",
            )
        ]
    )
    queries = PostgresApiQueries(engine)

    everything, total = queries.list_documents(DocumentFilter(), limit=1, offset=0)
    dev, dev_total = queries.list_documents(DocumentFilter(split="dev"), limit=10, offset=0)
    other_source, _ = queries.list_documents(
        DocumentFilter(split="dev", source="llm_zero"), limit=10, offset=0
    )

    assert (len(everything), total) == (1, 2)
    assert (dev_total, dev[0].max_level, dev[0].label_dataset) == (1, 80, "toxique")
    assert other_source[0].max_level is None


def test_detail_clauses_and_verdicts_of_a_document(engine: Engine) -> None:
    document_id = ingest(engine, 1, LabelDataset.TOXIC)
    PostgresSplitRepository(engine).assign({document_id: Split.DEV})
    clauses = PostgresDetectionRepository(engine).documents_in_split(Split.DEV)[0].clauses
    toxicity = PostgresToxicityRepository(engine)
    for clause in clauses:
        assert clause.clause_id is not None
        level = ToxicityLevel(70 if clause.position == 1 else 10)
        kind = ToxicityType.LEGALLY_TOXIC if clause.position == 1 else ToxicityType.HEALTHY
        toxicity.save(
            [ToxicityAssessment(clause.clause_id, AssessmentSource.RULES, kind, level, "R.")]
        )
    queries = PostgresApiQueries(engine)

    detail = queries.get_document(document_id)
    listed = queries.list_clauses(document_id, "regles")
    verdicts = queries.list_verdict_rows(document_id)

    assert detail is not None and detail.contract is not None
    assert detail.contract["trial_period_days"] == 90
    assert listed is not None
    assert [c.clause.position for c in listed] == [1, 2]
    assert listed[0].assessments[0].level == 70
    assert verdicts is not None
    assert (verdicts[0].max_level, verdicts[0].nb_flagged, verdicts[0].nb_clauses) == (70, 1, 2)
    assert queries.get_document(999) is None
    assert queries.list_clauses(999, None) is None


def test_review_is_stored_as_gold_and_never_overwrites_a_previous_review(engine: Engine) -> None:
    document_id = ingest(engine, 1, LabelDataset.TOXIC)
    PostgresSplitRepository(engine).assign({document_id: Split.DEV})
    clause = PostgresDetectionRepository(engine).documents_in_split(Split.DEV)[0].clauses[0]
    assert clause.clause_id is not None
    toxicity = PostgresToxicityRepository(engine)
    review = ReviewClause(
        queries=PostgresApiQueries(engine), toxicity=toxicity, clock=SystemClock()
    )

    review.execute(clause.clause_id, toxicity_type=ToxicityType.HEALTHY, level=5, annotator="Sam")
    review.execute(
        clause.clause_id, toxicity_type=ToxicityType.LEGALLY_TOXIC, level=90, annotator="Sam"
    )

    saved = toxicity.list_for_clause(clause.clause_id)
    assert len(saved) == 2
    assert all(a.is_gold and a.source is AssessmentSource.ANNOTATION for a in saved)


def test_health_probe_reports_ok_on_a_reachable_database(engine: Engine) -> None:
    assert PostgresHealthProbe(engine).database_status() == "ok"
