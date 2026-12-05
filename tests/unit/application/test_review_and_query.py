from datetime import UTC, datetime

import pytest

from etics.application.errors import NotFoundError
from etics.application.read_models import (
    ClauseView,
    ClauseWithAssessments,
    DocumentDetail,
    MethodVerdictRow,
)
from etics.application.use_cases.check_health import CheckHealth
from etics.application.use_cases.query_documents import QueryDocuments
from etics.application.use_cases.review_clause import ReviewClause
from etics.domain.services.document_verdict import MaxLevelPolicy
from etics.domain.value_objects import AssessmentSource, ToxicityType
from tests.fakes.fakes import (
    FakeHealthProbe,
    FixedClock,
    InMemoryApiQueries,
    InMemoryToxicityRepository,
)

CLAUSE = ClauseWithAssessments(ClauseView(7, 1, "Texte anonymisé"), ())
DETAIL = DocumentDetail(1, "c.pdf", "CDI", None, "dev", "toxique", "pdf", 2, None)
MOMENT = datetime(2026, 5, 1, 10, 0, tzinfo=UTC)


def reviewer(toxicity: InMemoryToxicityRepository) -> ReviewClause:
    queries = InMemoryApiQueries(details=[DETAIL], clauses={1: [CLAUSE]})
    return ReviewClause(queries=queries, toxicity=toxicity, clock=FixedClock(MOMENT))


def test_review_writes_a_gold_annotation_with_the_reviewer_and_timestamp() -> None:
    toxicity = InMemoryToxicityRepository()

    reviewer(toxicity).execute(
        7, toxicity_type=ToxicityType.LEGALLY_TOXIC, level=90, comment=" Abusive ", annotator="Sam"
    )

    saved = toxicity.saved[0]
    assert saved.source is AssessmentSource.ANNOTATION
    assert (saved.is_gold, saved.annotator, saved.justification) == (True, "Sam", "Abusive")
    assert saved.prompt_version == MOMENT.isoformat()


def test_review_uses_a_default_annotator_when_none_is_given() -> None:
    toxicity = InMemoryToxicityRepository()

    reviewer(toxicity).execute(7, toxicity_type=ToxicityType.HEALTHY, level=0, annotator="  ")

    assert toxicity.saved[0].annotator == "relecteur"


def test_review_of_an_unknown_clause_is_refused_and_writes_nothing() -> None:
    toxicity = InMemoryToxicityRepository()

    with pytest.raises(NotFoundError, match="999"):
        reviewer(toxicity).execute(999, toxicity_type=ToxicityType.HEALTHY, level=0)

    assert toxicity.saved == []


def query() -> QueryDocuments:
    row = MethodVerdictRow("regles", "", "", 70, 40.0, 2, 3)
    queries = InMemoryApiQueries(details=[DETAIL], verdicts={1: [row]})
    return QueryDocuments(queries=queries, policy=MaxLevelPolicy(threshold=50))


def test_verdict_applies_the_policy_threshold_to_each_method() -> None:
    verdicts = query().get_verdicts(1)

    assert [v.is_toxic for v in verdicts] == [True]


@pytest.mark.parametrize(("level", "expected"), [(None, None), (49, False), (50, True)])
def test_predicted_verdict_follows_the_threshold(level: int | None, expected: bool | None) -> None:
    assert query().is_toxic(level) is expected


def test_unknown_document_is_not_found() -> None:
    with pytest.raises(NotFoundError):
        query().get_document(404)
    with pytest.raises(NotFoundError):
        query().get_clauses(404, None)
    with pytest.raises(NotFoundError):
        query().get_verdicts(404)


@pytest.mark.parametrize(("database", "status"), [("ok", "ok"), ("indisponible", "degrade")])
def test_health_is_degraded_when_the_database_is_not_ok(database: str, status: str) -> None:
    health = CheckHealth(
        probe=FakeHealthProbe(database),
        llm_backend="groq",
        llm_model="m",
        llm_max_calls_per_run=10,
        llm_token_budget=100,
    )

    report = health.execute()

    assert (report.status, report.database, report.llm_max_calls_per_run) == (status, database, 10)
