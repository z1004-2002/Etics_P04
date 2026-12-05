"""Tests PostgreSQL de l'évaluation (scores par document) et du chargement de l'entrepôt."""

from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, text

from etics.application.errors import EvaluationRefusedError
from etics.application.evaluation import MethodKey
from etics.application.use_cases.evaluate_methods import EvaluateMethods
from etics.domain.entities import ToxicityAssessment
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
from etics.infrastructure.persistence.evaluation_repository import (
    PostgresEvaluationRepository,
    PostgresWarehouseLoader,
)
from etics.infrastructure.persistence.other_repositories import PostgresToxicityRepository
from tests.integration.test_detection_persistence import ingest

pytestmark = pytest.mark.integration

RULES = MethodKey("regles", "", "")


def assess(engine: Engine, clause_id: int, level: int, kind: ToxicityType) -> None:
    PostgresToxicityRepository(engine).save(
        [
            ToxicityAssessment(
                clause_id, AssessmentSource.RULES, kind, ToxicityLevel(level), "Règle."
            )
        ]
    )


@pytest.fixture
def populated(engine: Engine) -> Engine:
    """4 documents (2 par dossier) tous en `dev`, 2 clauses chacun."""
    labels = [
        LabelDataset.TOXIC,
        LabelDataset.TOXIC,
        LabelDataset.NON_TOXIC,
        LabelDataset.NON_TOXIC,
    ]
    ids = [ingest(engine, i, label) for i, label in enumerate(labels, start=1)]
    PostgresSplitRepository(engine).assign(dict.fromkeys(ids, Split.DEV))
    return engine


def all_clauses(engine: Engine) -> list[list[int]]:
    docs = PostgresDetectionRepository(engine).documents_in_split(Split.DEV)
    return [[c.clause_id for c in d.clauses if c.clause_id is not None] for d in docs]


def test_document_score_is_the_maximum_level_of_its_clauses(populated: Engine) -> None:
    for clause_ids, level in zip(all_clauses(populated), (90, 60, 50, 10), strict=True):
        assess(populated, clause_ids[0], level, ToxicityType.LEGALLY_TOXIC)
        assess(populated, clause_ids[1], 5, ToxicityType.HEALTHY)

    scores = PostgresEvaluationRepository(populated).scores(Split.DEV)

    assert [(s.method, s.score) for s in scores] == [
        (RULES, 90),
        (RULES, 60),
        (RULES, 50),
        (RULES, 10),
    ]


def test_a_document_with_only_some_clauses_evaluated_has_no_score(populated: Engine) -> None:
    clauses = all_clauses(populated)
    assess(populated, clauses[0][0], 90, ToxicityType.LEGALLY_TOXIC)  # 1 clause sur 2
    for clause_ids in clauses[1:]:
        for clause_id in clause_ids:
            assess(populated, clause_id, 10, ToxicityType.HEALTHY)

    scores = PostgresEvaluationRepository(populated).scores(Split.DEV)

    assert len(scores) == 3


def test_evaluation_is_refused_on_the_database_when_other_splits_are_empty(
    populated: Engine,
) -> None:
    for clause_ids, level in zip(all_clauses(populated), (90, 60, 50, 10), strict=True):
        for clause_id in clause_ids:
            assess(populated, clause_id, level, ToxicityType.LEGALLY_TOXIC)
    # les splits `train` et `test` sont vides : le garde-fou doit refuser
    use_case = EvaluateMethods(
        repository=PostgresEvaluationRepository(populated), min_precision=0.7
    )

    with pytest.raises(EvaluationRefusedError, match="classe absente"):
        use_case.execute(Split.DEV)


@pytest.fixture
def dwh_schema(engine: Engine) -> Iterator[str]:
    with engine.connect() as connection:
        name = f"{connection.execute(text('SELECT current_schema()')).scalar_one()}_dwh"
    yield name
    with engine.begin() as connection:
        connection.execute(text(f"DROP SCHEMA IF EXISTS {name} CASCADE"))


def test_warehouse_is_loaded_and_reloaded_without_duplicates(
    populated: Engine, dwh_schema: str
) -> None:
    for clause_ids, level in zip(all_clauses(populated), (90, 60, 50, 10), strict=True):
        for clause_id in clause_ids:
            assess(populated, clause_id, level, ToxicityType.LEGALLY_TOXIC)
    loader = PostgresWarehouseLoader(populated, dwh_schema)

    first = loader.load()
    second = loader.load()

    assert first.counts == second.counts
    assert first.counts["dim_document"] == 4
    assert first.counts["fact_toxicite_clause"] == 8
    assert first.counts["fact_verdict_document"] == 4
    assert first.counts["fact_contrat"] == 4
    assert first.counts["dim_toxicite"] == 9
    with populated.connect() as connection:
        reference = connection.execute(
            text(
                f"SELECT count(*) FROM {dwh_schema}.fact_verdict_document "
                "WHERE is_toxique_ref AND is_correct"
            )
        ).scalar_one()
    assert reference == 2
