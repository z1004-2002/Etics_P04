from pathlib import Path

from etics.application.use_cases.inspect_document import InspectDocument
from tests.fakes.fakes import FakeAnonymizer, FakeParagraphSplitter, FakeTextExtractor


def test_inspection_returns_anonymized_numbered_paragraphs(tmp_path: Path) -> None:
    path = tmp_path / "contrat.txt"
    path.write_text("Contrat de Jean Dupont\nEssai de 2 mois", encoding="utf-8")
    use_case = InspectDocument(
        text_extractor=FakeTextExtractor(),
        anonymizer=FakeAnonymizer(),
        splitter=FakeParagraphSplitter(),
    )

    report = use_case.execute(path)

    assert [p.paragraph_id for p in report.paragraphs] == ["P1", "P2"]
    assert report.paragraphs[0].text == "Contrat de [NOM]"
    assert report.file_format == "txt"
