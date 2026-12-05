from datetime import datetime
from pathlib import Path

import pytest

from etics.application.dto import ContractExtraction, ExtractionPlan, IngestStatus
from etics.application.errors import LLMBudgetExceededError
from etics.application.label_folders import LabelFolders
from etics.application.use_cases.compute_quality import ComputeQuality, QualityConfig
from etics.application.use_cases.ingest_document import IngestDocument
from etics.application.use_cases.ingest_folder import IngestFolder
from etics.domain.entities import Clause, Contract
from etics.domain.errors import InvalidValueError
from etics.domain.value_objects import LabelDataset
from tests.fakes.fakes import (
    FakeAnonymizer,
    FakeContractExtractor,
    FakeInventory,
    FakeParagraphSplitter,
    FakePlanner,
    FakeTextExtractor,
    FixedClock,
    InMemoryIngestionRepository,
)

FOLDERS = LabelFolders("toxique", "non_toxique")


def extraction() -> ContractExtraction:
    return ContractExtraction((Clause(position=1, text="x"),), Contract())


class Setup:
    def __init__(self, extractor: FakeContractExtractor | None = None) -> None:
        self.extractor = extractor or FakeContractExtractor(extraction())
        self.repository = InMemoryIngestionRepository()
        text_extractor = FakeTextExtractor()
        ingest = IngestDocument(
            text_extractor=text_extractor,
            anonymizer=FakeAnonymizer(),
            splitter=FakeParagraphSplitter(),
            contract_extractor=self.extractor,
            quality=ComputeQuality(config=QualityConfig((), {})),
            repository=self.repository,
            clock=FixedClock(datetime(2026, 1, 1)),
        )
        self.folder = IngestFolder(
            inventory=FakeInventory(),
            text_extractor=text_extractor,
            ingest=ingest,
            planner=FakePlanner(),
            label_folders=FOLDERS,
        )


def write(root: Path, relative: str, content: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def test_label_is_deduced_from_the_parent_folder_name(tmp_path: Path) -> None:
    write(tmp_path, "toxique/a.txt", "contrat a")
    write(tmp_path, "non_toxique/b.txt", "contrat b")
    setup = Setup()

    report = setup.folder.execute(tmp_path)

    labels = {i.path.name: i.label_dataset for i in report.items}
    assert labels == {"a.txt": LabelDataset.TOXIC, "b.txt": LabelDataset.NON_TOXIC}
    saved = setup.repository.saved.values()
    stored = {s.document.filename: s.document.label_dataset for s in saved}
    assert stored == labels


def test_unknown_parent_folder_gives_no_label_and_a_warning(tmp_path: Path) -> None:
    write(tmp_path, "autre/c.txt", "contrat c")

    report = Setup().folder.execute(tmp_path)

    assert report.items[0].label_dataset is None
    assert "dossier parent inconnu" in (report.items[0].warning or "")
    assert report.items[0].status is IngestStatus.ACCEPTED


def test_same_sha256_in_both_folders_is_a_blocking_rejection_with_reason(tmp_path: Path) -> None:
    write(tmp_path, "toxique/x.txt", "meme contenu")
    write(tmp_path, "non_toxique/y.txt", "meme contenu")
    write(tmp_path, "toxique/z.txt", "autre contenu")
    setup = Setup()

    report = setup.folder.execute(tmp_path)

    status = {i.path.name: i.status for i in report.items}
    assert status["x.txt"] is status["y.txt"] is IngestStatus.REJECTED
    assert status["z.txt"] is IngestStatus.ACCEPTED
    assert "deux dossiers" in (report.items[0].reason or "")
    assert len(setup.repository.saved) == 1


def test_rerun_creates_no_duplicate(tmp_path: Path) -> None:
    write(tmp_path, "toxique/a.txt", "contrat a")
    setup = Setup()
    setup.folder.execute(tmp_path)

    report = setup.folder.execute(tmp_path)

    assert report.items[0].status is IngestStatus.DUPLICATE
    assert len(setup.repository.saved) == 1
    assert len(setup.extractor.received) == 1


def test_rejected_document_is_reported_with_its_reason_and_not_loaded(tmp_path: Path) -> None:
    write(tmp_path, "toxique/a.txt", "contrat a")
    setup = Setup(FakeContractExtractor(rejection="citation introuvable"))

    report = setup.folder.execute(tmp_path)

    assert (report.items[0].status, report.items[0].reason) == (
        IngestStatus.REJECTED,
        "citation introuvable",
    )
    assert setup.repository.saved == {}


def test_unreadable_file_is_rejected_with_a_reason(tmp_path: Path) -> None:
    (tmp_path / "toxique").mkdir()
    (tmp_path / "toxique" / "vide.txt").write_bytes(b"\xff\xfe")

    report = Setup().folder.execute(tmp_path)

    assert report.items[0].status is IngestStatus.REJECTED
    assert report.items[0].reason


def test_llm_ceiling_stops_cleanly_and_reports_remaining_files(tmp_path: Path) -> None:
    for name in ("a", "b", "c"):
        write(tmp_path, f"toxique/{name}.txt", f"contrat {name}")
    failure = LLMBudgetExceededError("plafond")
    extractor = FakeContractExtractor(extraction(), fail_after=1, failure=failure)
    setup = Setup(extractor)

    report = setup.folder.execute(tmp_path)

    assert [i.status for i in report.items] == [
        IngestStatus.ACCEPTED,
        IngestStatus.NOT_PROCESSED,
        IngestStatus.NOT_PROCESSED,
    ]
    assert len(setup.repository.saved) == 1


def test_dry_run_plans_without_extracting_or_writing(tmp_path: Path) -> None:
    write(tmp_path, "toxique/a.txt", "contrat a")
    write(tmp_path, "non_toxique/b.txt", "contrat b")
    setup = Setup()

    report = setup.folder.execute(tmp_path, dry_run=True)

    assert report.dry_run
    assert report.count(IngestStatus.PLANNED) == 2
    assert (report.nb_calls, report.estimated_prompt_tokens) == (2, 200)
    assert setup.extractor.received == []
    assert setup.repository.saved == {}


def test_label_folders_need_exactly_two_names() -> None:
    with pytest.raises(InvalidValueError):
        LabelFolders.from_names(["toxique"])
    assert LabelFolders.from_names(["t", "n"]) == LabelFolders("t", "n")


def test_plan_type_is_an_extraction_plan() -> None:
    assert isinstance(FakePlanner().plan(None), ExtractionPlan)  # type: ignore[arg-type]
