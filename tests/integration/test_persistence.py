"""Tests d'intégration PostgreSQL : schéma temporaire, supprimé en fin de test."""

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import Engine, text

from etics.application.dto import IngestedDocument
from etics.domain.entities import (
    Clause,
    Contract,
    Document,
    LegalReference,
    QualityCheck,
    ToxicityAssessment,
)
from etics.domain.value_objects import (
    AssessmentSource,
    ChiffrageStatus,
    LabelDataset,
    ToxicityLevel,
    ToxicityType,
)
from etics.infrastructure.config import Settings
from etics.infrastructure.persistence.database import create_db_engine, init_schema
from etics.infrastructure.persistence.ingestion_repository import PostgresIngestionRepository
from etics.infrastructure.persistence.other_repositories import (
    PostgresLegalReferenceRepository,
    PostgresQualityCheckRepository,
    PostgresToxicityRepository,
)

pytestmark = pytest.mark.integration

DATABASE_URL = Settings().database_url


@pytest.fixture
def engine() -> Iterator[Engine]:
    if not DATABASE_URL:
        pytest.skip("DATABASE_URL absent")
    schema = f"etics_test_{uuid.uuid4().hex[:8]}"
    admin = create_db_engine(DATABASE_URL)
    with admin.begin() as connection:
        connection.execute(text(f"CREATE SCHEMA {schema}"))
    scoped = create_db_engine(DATABASE_URL, schema=schema)
    init_schema(scoped)
    yield scoped
    scoped.dispose()
    with admin.begin() as connection:
        connection.execute(text(f"DROP SCHEMA {schema} CASCADE"))
    admin.dispose()


def make_ingested(sha256: str = "a" * 64) -> IngestedDocument:
    document = Document(
        sha256=sha256,
        filename="contrat.txt",
        file_format="txt",
        text_clean="texte anonymisé",
        label_dataset=LabelDataset.TOXIC,
        collected_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    clauses = (
        Clause(position=1, text="Clause un", details={"paragraphs": ["P1"]}),
        Clause(position=2, text="Clause deux"),
    )
    contract = Contract(
        trial_period_days=90,
        monthly_gross_full_time=Decimal("1750.00"),
        chiffrage_status=ChiffrageStatus.FIXED,
    )
    return IngestedDocument(document, clauses, contract)


def count(engine: Engine, table: str) -> int:
    with engine.connect() as connection:
        return int(connection.execute(text(f"SELECT count(*) FROM {table}")).scalar_one())


def test_schema_has_six_tables_and_the_verdict_view(engine: Engine) -> None:
    with engine.connect() as connection:
        tables = connection.execute(
            text(
                "SELECT table_name, table_type FROM information_schema.tables "
                "WHERE table_schema = current_schema()"
            )
        ).all()

    assert sum(1 for _, kind in tables if kind == "BASE TABLE") == 6
    assert ("v_verdict_document", "VIEW") in tables


def test_init_schema_is_idempotent(engine: Engine) -> None:
    init_schema(engine)

    assert count(engine, "document") == 0


def test_save_then_read_back_document_clauses_and_contract(engine: Engine) -> None:
    repository = PostgresIngestionRepository(engine)

    document_id = repository.save(make_ingested())

    assert repository.find_document_id_by_sha256("a" * 64) == document_id
    with engine.connect() as connection:
        row = connection.execute(text("SELECT label_dataset, label_source FROM document")).one()
        essai = connection.execute(text("SELECT essai_duree_jours FROM contrat")).scalar_one()
        details = connection.execute(
            text("SELECT details FROM clause WHERE position = 1")
        ).scalar_one()
    assert tuple(row) == ("toxique", "dossier")
    assert essai == 90
    assert details == {"paragraphs": ["P1"]}
    assert count(engine, "clause") == 2


def test_saving_same_sha256_twice_creates_no_duplicate(engine: Engine) -> None:
    repository = PostgresIngestionRepository(engine)
    first = repository.save(make_ingested())

    second = repository.save(make_ingested())

    assert second == first
    assert (count(engine, "document"), count(engine, "clause"), count(engine, "contrat")) == (
        1,
        2,
        1,
    )


def test_failed_save_is_rolled_back(engine: Engine) -> None:
    ingested = make_ingested()
    duplicated_positions = IngestedDocument(
        ingested.document,
        (Clause(position=1, text="a"), Clause(position=1, text="b")),
        ingested.contract,
    )

    with pytest.raises(Exception, match="duplicate key"):
        PostgresIngestionRepository(engine).save(duplicated_positions)

    assert count(engine, "document") == 0


def test_deleting_a_document_cascades(engine: Engine) -> None:
    PostgresIngestionRepository(engine).save(make_ingested())

    with engine.begin() as connection:
        connection.execute(text("DELETE FROM document"))

    assert (count(engine, "clause"), count(engine, "contrat")) == (0, 0)


def test_level_outside_0_100_is_rejected_by_the_database(engine: Engine) -> None:
    PostgresIngestionRepository(engine).save(make_ingested())

    with pytest.raises(Exception, match="level_pct"), engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO toxicite (clause_id, source, toxicity_type, level_pct) "
                "SELECT clause_id, 'regles', 'saine', 101 FROM clause LIMIT 1"
            )
        )


def test_toxicity_is_saved_once_and_read_back(engine: Engine) -> None:
    PostgresIngestionRepository(engine).save(make_ingested())
    with engine.connect() as connection:
        clause_id = int(connection.execute(text("SELECT min(clause_id) FROM clause")).scalar_one())
    assessment = ToxicityAssessment(
        clause_id=clause_id,
        source=AssessmentSource.RULES,
        toxicity_type=ToxicityType.LEGALLY_TOXIC,
        level=ToxicityLevel(80),
        justification="essai trop long",
        cited_sources=("L1221-19",),
    )
    repository = PostgresToxicityRepository(engine)

    repository.save([assessment])
    repository.save([assessment])

    stored = repository.list_for_clause(clause_id)
    assert len(stored) == 1
    assert stored[0].level == ToxicityLevel(80)
    assert stored[0].cited_sources == ("L1221-19",)


def test_verdict_view_aggregates_by_document_and_source(engine: Engine) -> None:
    PostgresIngestionRepository(engine).save(make_ingested())
    with engine.connect() as connection:
        clause_ids = [r[0] for r in connection.execute(text("SELECT clause_id FROM clause"))]
    repository = PostgresToxicityRepository(engine)
    repository.save(
        [
            ToxicityAssessment(
                clause_ids[0], AssessmentSource.RULES, ToxicityType.HEALTHY, ToxicityLevel(10), ""
            ),
            ToxicityAssessment(
                clause_ids[1],
                AssessmentSource.RULES,
                ToxicityType.LEGALLY_TOXIC,
                ToxicityLevel(90),
                "",
            ),
        ]
    )

    with engine.connect() as connection:
        row = connection.execute(
            text(
                "SELECT nb_clauses, nb_clauses_toxiques, niveau_max, type_verdict "
                "FROM v_verdict_document"
            )
        ).one()

    assert tuple(row) == (2, 1, 90, "toxique_juridiquement")


def test_legal_reference_upsert_is_idempotent(engine: Engine) -> None:
    reference = LegalReference(kind="article", name="L1221-19", text="texte exact")
    repository = PostgresLegalReferenceRepository(engine)

    first = repository.upsert([reference])
    second = repository.upsert([reference])

    assert (first, second) == (1, 0)
    assert count(engine, "reference_juridique") == 1


def test_quality_checks_are_stored(engine: Engine) -> None:
    PostgresQualityCheckRepository(engine).add(
        [QualityCheck("document", 1, "completude", "champ_manquant", "avertissement", "salaire")]
    )

    assert count(engine, "controle_qualite") == 1
