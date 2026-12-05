from datetime import date
from pathlib import Path

from etics.application.dto import ExtractedText
from etics.application.errors import TextExtractionError
from etics.application.legal import ParsedArticle, ParseReport
from etics.application.use_cases.load_legal_reference import LoadLegalReference
from etics.application.use_cases.search_legal_reference import SearchLegalReference
from tests.fakes.fakes import (
    FakeEmbedder,
    InMemoryLegalReferenceRepository,
    InMemoryVectorStore,
)

ARTICLES = (
    ParsedArticle("L1221-19", "La periode d'essai du contrat est limitee dans sa duree.", (), None),
    ParsedArticle("R1234-2", "L'indemnite de licenciement suit un calcul reglementaire.", (), None),
    ParsedArticle("D3141-3", "Les conges payes s'acquierent chaque mois de travail.", (), None),
)


class FakePdfExtractor:
    def extract(self, path: Path) -> ExtractedText:
        if path.name == "illisible.pdf":
            raise TextExtractionError("PDF illisible")
        return ExtractedText("sha", "texte", "pdf")


class PdfInventory:
    def list_documents(self, folder: Path) -> list[Path]:
        return sorted(p for p in folder.iterdir() if p.is_file())


class FakeParser:
    def parse(self, extracted: ExtractedText, *, default_version: date | None) -> ParseReport:
        return ParseReport(ARTICLES)


class Setup:
    def __init__(self) -> None:
        self.repository = InMemoryLegalReferenceRepository()
        self.store = InMemoryVectorStore()
        self.embedder = FakeEmbedder()
        self.load = LoadLegalReference(
            inventory=PdfInventory(),
            text_extractor=FakePdfExtractor(),
            parser=FakeParser(),
            repository=self.repository,
            embedder=self.embedder,
            store=self.store,
        )
        self.search = SearchLegalReference(embedder=self.embedder, store=self.store)


def folder_with(tmp_path: Path, *names: str) -> Path:
    for name in names:
        (tmp_path / name).write_text("x", encoding="utf-8")
    return tmp_path


def test_load_stores_and_indexes_every_article(tmp_path: Path) -> None:
    setup = Setup()

    report = setup.load.execute(folder_with(tmp_path, "code.pdf"))

    assert (report.inserted, report.indexed) == (3, 3)
    assert {name for name, _ in setup.repository.references} == {"L1221-19", "R1234-2", "D3141-3"}


def test_second_load_creates_no_duplicate(tmp_path: Path) -> None:
    setup = Setup()
    folder = folder_with(tmp_path, "code.pdf")
    setup.load.execute(folder)

    report = setup.load.execute(folder)

    assert report.inserted == 0
    assert len(setup.repository.references) == 3
    assert len(setup.store.collections["reference_juridique"]) == 3


def test_unreadable_pdf_is_reported_not_hidden(tmp_path: Path) -> None:
    report = Setup().load.execute(folder_with(tmp_path, "illisible.pdf"))

    assert report.files[0].error == "PDF illisible"
    assert report.indexed == 0


def test_only_pdf_files_are_read(tmp_path: Path) -> None:
    report = Setup().load.execute(folder_with(tmp_path, "notes.txt", "code.pdf"))

    assert [f.path.name for f in report.files] == ["code.pdf"]


def test_search_returns_the_expected_article_first(tmp_path: Path) -> None:
    setup = Setup()
    setup.load.execute(folder_with(tmp_path, "code.pdf"))

    hits = setup.search.execute("duree de la periode d'essai", limit=2)

    assert hits[0].metadata["number"] == "L1221-19"
    assert len(hits) == 2


def test_search_on_an_empty_index_returns_nothing() -> None:
    assert Setup().search.execute("periode d'essai") == []
