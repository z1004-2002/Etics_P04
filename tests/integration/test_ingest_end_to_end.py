"""Ingestion de bout en bout sur PostgreSQL (schéma temporaire) avec le client hors ligne."""

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import Engine, text

from etics.application.dto import IngestStatus
from etics.application.label_folders import LabelFolders
from etics.application.ports.llm_client import LLMClient
from etics.application.use_cases.compute_quality import ComputeQuality
from etics.application.use_cases.extract_contract import ExtractContract
from etics.application.use_cases.ingest_document import IngestDocument
from etics.application.use_cases.ingest_folder import IngestFolder
from etics.container import PROMPTS_DIR, QUALITY_CONFIG
from etics.infrastructure.config import Settings
from etics.infrastructure.extraction.file_inventory import FileSystemInventory
from etics.infrastructure.extraction.file_text_extractor import FileTextExtractor
from etics.infrastructure.extraction.paragraph_splitter import BlankLineParagraphSplitter
from etics.infrastructure.extraction.regex_anonymizer import RegexAnonymizer
from etics.infrastructure.llm.prompt_provider import FilePromptProvider
from etics.infrastructure.llm.stub_client import StubLLMClient
from etics.infrastructure.persistence.database import create_db_engine, init_schema
from etics.infrastructure.persistence.ingestion_repository import PostgresIngestionRepository
from etics.infrastructure.quality_config import load_quality_config
from tests.fixtures.pdf_builder import write_synthetic_folder

pytestmark = pytest.mark.integration

DATABASE_URL = Settings().database_url


class FixedClock:
    def now(self) -> datetime:
        return datetime(2026, 1, 1, tzinfo=UTC)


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


def build(engine: Engine) -> IngestFolder:
    llm: LLMClient = StubLLMClient()
    prompts = FilePromptProvider(PROMPTS_DIR)
    extractor = ExtractContract(llm=llm, prompts=prompts, clock=FixedClock())
    text_extractor = FileTextExtractor()
    ingest = IngestDocument(
        text_extractor=text_extractor,
        anonymizer=RegexAnonymizer(),
        splitter=BlankLineParagraphSplitter(),
        contract_extractor=extractor,
        quality=ComputeQuality(config=load_quality_config(QUALITY_CONFIG)),
        repository=PostgresIngestionRepository(engine),
        clock=FixedClock(),
    )
    return IngestFolder(
        inventory=FileSystemInventory(),
        text_extractor=text_extractor,
        ingest=ingest,
        planner=extractor,
        label_folders=LabelFolders("toxique", "non_toxique"),
    )


def counts(engine: Engine) -> dict[str, int]:
    tables = ("document", "clause", "contrat", "controle_qualite")
    with engine.connect() as connection:
        return {
            table: int(connection.execute(text(f"SELECT count(*) FROM {table}")).scalar_one())
            for table in tables
        }


def test_three_synthetic_contracts_are_loaded_then_rerun_is_idempotent(
    engine: Engine, tmp_path: Path
) -> None:
    folder = write_synthetic_folder(tmp_path / "contrats")
    ingest = build(engine)

    first = ingest.execute(folder)
    after_first = counts(engine)
    second = ingest.execute(folder)

    assert first.count(IngestStatus.ACCEPTED) == 3
    assert second.count(IngestStatus.DUPLICATE) == 3
    assert counts(engine) == after_first
    assert (after_first["document"], after_first["contrat"]) == (3, 3)
    assert after_first["clause"] >= 3
    assert after_first["controle_qualite"] > 0
    with engine.connect() as connection:
        rows = connection.execute(text("SELECT filename, label_dataset FROM document")).all()
        labels = {row.filename: row.label_dataset for row in rows}
        query = text("SELECT DISTINCT label_source FROM document")
        sources = connection.execute(query).scalars().all()
    assert labels == {
        "contrat_a.pdf": "toxique",
        "contrat_b.pdf": "toxique",
        "contrat_c.pdf": "non_toxique",
    }
    assert sources == ["dossier"]
