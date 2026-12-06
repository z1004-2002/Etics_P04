import hashlib
from pathlib import Path
from typing import Any

import docx
import pytest

from etics.application.dto import AnonymizedText
from etics.application.errors import TextExtractionError
from etics.infrastructure.extraction import file_text_extractor
from etics.infrastructure.extraction.file_text_extractor import FileTextExtractor
from etics.infrastructure.extraction.paragraph_splitter import BlankLineParagraphSplitter
from tests.fixtures.pdf_builder import build_pdf, write_synthetic_contract


@pytest.fixture
def contract_pdf(tmp_path: Path) -> Path:
    return write_synthetic_contract(tmp_path / "contrat.pdf")


def test_pdf_text_is_cleaned_and_hashed(contract_pdf: Path) -> None:
    result = FileTextExtractor().extract(contract_pdf)

    assert result.sha256 == hashlib.sha256(contract_pdf.read_bytes()).hexdigest()
    assert (result.file_format, result.nb_pages, result.ocr_used) == ("pdf", 2, False)
    assert "fonctions au siege" in result.text  # mot coupé recollé
    assert "Page 1 / 2" not in result.text  # pied de page retiré
    assert "ACME Conseil SAS - Contrat de travail" not in result.text  # en-tête retiré


def test_text_rebuilt_from_numbered_paragraphs_is_identical_to_cleaned_text(
    contract_pdf: Path,
) -> None:
    cleaned = FileTextExtractor().extract(contract_pdf).text

    paragraphs = BlankLineParagraphSplitter().split(AnonymizedText(cleaned))

    assert "\n\n".join(p.text for p in paragraphs) == cleaned
    assert len(paragraphs) > 1


def test_docx_paragraphs_and_tables_are_read_in_order(tmp_path: Path) -> None:
    document = docx.Document()
    document.add_paragraph("Article 1 - Objet")
    table = document.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Salaire"
    table.rows[0].cells[1].text = "2 000 euros"
    document.add_paragraph("Fin du contrat.")
    path = tmp_path / "contrat.docx"
    document.save(str(path))

    result = FileTextExtractor().extract(path)

    assert result.file_format == "docx"
    assert result.text.index("Salaire | 2 000 euros") < result.text.index("Fin du contrat.")


def test_txt_file_is_read(tmp_path: Path) -> None:
    path = tmp_path / "contrat.txt"
    path.write_text("Article 1\nContenu.", encoding="utf-8")

    assert FileTextExtractor().extract(path).text.startswith("Article 1")


def test_unsupported_format_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "contrat.odt"
    path.write_bytes(b"x")

    with pytest.raises(TextExtractionError, match="non pris en charge"):
        FileTextExtractor().extract(path)


def test_corrupted_pdf_is_rejected_with_a_message(tmp_path: Path) -> None:
    path = tmp_path / "casse.pdf"
    path.write_bytes(b"pas un pdf")

    with pytest.raises(TextExtractionError, match="PDF illisible"):
        FileTextExtractor().extract(path)


def test_pdf_without_text_is_rejected_when_ocr_is_disabled(tmp_path: Path) -> None:
    path = tmp_path / "scan.pdf"
    path.write_bytes(build_pdf([[]]))

    with pytest.raises(TextExtractionError, match="OCR_ENABLED"):
        FileTextExtractor().extract(path)


def test_ocr_is_used_only_for_pages_without_text(tmp_path: Path) -> None:
    path = tmp_path / "mixte.pdf"
    path.write_bytes(build_pdf([["Page avec texte."], []]))
    ocr_calls: list[Any] = []

    def fake_ocr(page: Any) -> str:
        ocr_calls.append(page)
        return "Texte reconnu par OCR."

    result = FileTextExtractor(ocr=fake_ocr).extract(path)

    assert len(ocr_calls) == 1
    assert result.ocr_used
    assert "Texte reconnu par OCR." in result.text


def test_pdf_pages_stay_in_order_across_batches(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Un gros PDF est lu par lots (évite de saturer la RAM) : l'ordre des pages est préservé."""
    monkeypatch.setattr(file_text_extractor, "_PDF_PAGE_BATCH", 1)
    path = tmp_path / "trois_pages.pdf"
    path.write_bytes(build_pdf([["Page un."], ["Page deux."], ["Page trois."]]))

    result = FileTextExtractor().extract(path)

    assert result.nb_pages == 3
    assert (
        result.text.index("Page un")
        < result.text.index("Page deux")
        < result.text.index("Page trois")
    )


def test_ocr_still_targets_the_right_page_when_read_by_batch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(file_text_extractor, "_PDF_PAGE_BATCH", 1)
    path = tmp_path / "mixte.pdf"
    path.write_bytes(build_pdf([["Page avec texte."], []]))
    ocr_calls: list[Any] = []

    def fake_ocr(page: Any) -> str:
        ocr_calls.append(page.page_number)
        return "Texte reconnu par OCR."

    result = FileTextExtractor(ocr=fake_ocr).extract(path)

    assert ocr_calls == [2]
    assert "Texte reconnu par OCR." in result.text
