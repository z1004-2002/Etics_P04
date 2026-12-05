from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pytest

from etics.application.dto import ContractExtraction, IngestRequest, IngestStatus
from etics.application.use_cases.compute_quality import ComputeQuality, QualityConfig
from etics.application.use_cases.ingest_document import IngestDocument
from etics.domain.entities import Clause, Contract
from etics.domain.value_objects import ContractType, LabelDataset
from tests.fakes.fakes import (
    FakeAnonymizer,
    FakeContractExtractor,
    FakeParagraphSplitter,
    FakeTextExtractor,
    FixedClock,
    InMemoryIngestionRepository,
)

CONTRACT_TEXT = "Contrat de Jean Dupont\nPériode d'essai de 2 mois"
MOMENT = datetime(2026, 1, 1, 12, 0)
TRACKED = ("trial_period_days", "job_title")


def make_extraction() -> ContractExtraction:
    clauses = (Clause(position=1, text="Période d'essai de 2 mois"),)
    return ContractExtraction(clauses=clauses, contract=Contract(trial_period_days=60))


class Setup:
    def __init__(self, extractor: FakeContractExtractor) -> None:
        self.anonymizer = FakeAnonymizer()
        self.extractor = extractor
        self.repository = InMemoryIngestionRepository()
        self.use_case = IngestDocument(
            text_extractor=FakeTextExtractor(),
            anonymizer=self.anonymizer,
            splitter=FakeParagraphSplitter(),
            contract_extractor=extractor,
            quality=ComputeQuality(config=QualityConfig(TRACKED, {})),
            repository=self.repository,
            clock=FixedClock(MOMENT),
        )


@pytest.fixture
def contract_file(tmp_path: Path) -> Path:
    path = tmp_path / "contrat.txt"
    path.write_text(CONTRACT_TEXT, encoding="utf-8")
    return path


def test_ingest_accepts_and_stores_document_clauses_and_contract(contract_file: Path) -> None:
    setup = Setup(FakeContractExtractor(make_extraction()))

    outcome = setup.use_case.execute(IngestRequest(contract_file, label_dataset=LabelDataset.TOXIC))

    assert outcome.status is IngestStatus.ACCEPTED
    assert outcome.document_id is not None
    stored = setup.repository.saved[outcome.document_id]
    assert stored.document.label_dataset is LabelDataset.TOXIC
    assert stored.document.collected_at == MOMENT
    assert stored.contract.trial_period_days == 60
    assert len(stored.clauses) == 1


def test_contract_type_from_extraction_is_stored_on_the_document(contract_file: Path) -> None:
    extraction = ContractExtraction(
        clauses=(Clause(position=1, text="x"),), contract=Contract(), contract_type=ContractType.CDD
    )
    setup = Setup(FakeContractExtractor(extraction))

    outcome = setup.use_case.execute(IngestRequest(contract_file))

    assert outcome.document_id is not None
    assert setup.repository.saved[outcome.document_id].document.contract_type is ContractType.CDD


def test_llm_stage_only_sees_anonymized_numbered_paragraphs(contract_file: Path) -> None:
    setup = Setup(FakeContractExtractor(make_extraction()))

    setup.use_case.execute(IngestRequest(contract_file))

    received = setup.extractor.received[0]
    assert "Jean Dupont" not in received.text
    assert [p.paragraph_id for p in received.paragraphs] == ["P1", "P2"]
    assert "[NOM]" in received.paragraphs[0].text


def test_stored_text_is_anonymized(contract_file: Path) -> None:
    setup = Setup(FakeContractExtractor(make_extraction()))

    outcome = setup.use_case.execute(IngestRequest(contract_file))

    assert outcome.document_id is not None
    assert "Jean Dupont" not in setup.repository.saved[outcome.document_id].document.text_clean


def test_second_ingestion_is_a_duplicate_and_skips_anonymization_and_llm(
    contract_file: Path,
) -> None:
    setup = Setup(FakeContractExtractor(make_extraction()))
    first = setup.use_case.execute(IngestRequest(contract_file))

    second = setup.use_case.execute(IngestRequest(contract_file))

    assert second.status is IngestStatus.DUPLICATE
    assert second.document_id == first.document_id
    assert len(setup.repository.saved) == 1
    assert len(setup.extractor.received) == 1
    assert setup.anonymizer.calls == 1


def test_rejected_extraction_is_reported_with_reason_and_not_stored(contract_file: Path) -> None:
    setup = Setup(FakeContractExtractor(rejection="citation introuvable"))

    outcome = setup.use_case.execute(IngestRequest(contract_file))

    assert outcome.status is IngestStatus.REJECTED
    assert outcome.reason == "citation introuvable"
    assert setup.repository.saved == {}


def test_unknown_label_is_stored_as_none(contract_file: Path) -> None:
    setup = Setup(FakeContractExtractor(make_extraction()))

    outcome = setup.use_case.execute(IngestRequest(contract_file))

    assert outcome.document_id is not None
    assert setup.repository.saved[outcome.document_id].document.label_dataset is None


def test_completeness_and_findings_are_stored_with_the_document(contract_file: Path) -> None:
    setup = Setup(FakeContractExtractor(make_extraction()))

    outcome = setup.use_case.execute(IngestRequest(contract_file))

    assert outcome.document_id is not None
    stored = setup.repository.saved[outcome.document_id]
    assert stored.contract.completeness_pct == Decimal("50.00")  # essai renseigné, poste absent
    assert [f.rule for f in stored.findings if f.rule == "champ_manquant"] == ["champ_manquant"]


def test_blocking_quality_finding_rejects_the_document_without_loading_it(
    contract_file: Path,
) -> None:
    bad = ContractExtraction(
        clauses=(Clause(position=1, text="x"),), contract=Contract(weekly_hours=Decimal(200))
    )
    setup = Setup(FakeContractExtractor(bad))

    outcome = setup.use_case.execute(IngestRequest(contract_file))

    assert outcome.status is IngestStatus.REJECTED
    assert "valeur_hors_plage" in (outcome.reason or "")
    assert setup.repository.saved == {}


def test_outcome_exposes_the_quality_report_with_missing_tracked_fields(
    contract_file: Path,
) -> None:
    setup = Setup(FakeContractExtractor(make_extraction()))

    outcome = setup.use_case.execute(IngestRequest(contract_file))

    assert outcome.quality is not None
    assert outcome.quality.tracked_fields == TRACKED
    assert outcome.quality.missing_fields == ("job_title",)
