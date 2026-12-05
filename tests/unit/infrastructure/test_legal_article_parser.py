from datetime import date
from pathlib import Path

import pytest

from etics.application.dto import ExtractedText
from etics.infrastructure.extraction.file_text_extractor import FileTextExtractor
from etics.infrastructure.legal.article_parser import RegexLegalArticleParser, parse_french_date
from tests.fixtures.pdf_builder import write_synthetic_legal_pdf

PARSER = RegexLegalArticleParser()


def extracted(text: str, pages: tuple[str, ...] = ()) -> ExtractedText:
    return ExtractedText("sha", text, "pdf", len(pages) or None, pages=pages)


def test_synthetic_pdf_gives_exactly_five_articles_with_the_right_numbers(tmp_path: Path) -> None:
    pdf = write_synthetic_legal_pdf(tmp_path / "code.pdf")

    report = PARSER.parse(FileTextExtractor().extract(pdf), default_version=None)

    assert [a.number for a in report.articles] == [
        "L1221-1",
        "L1221-19",
        "L1221-20",
        "R1234-2",
        "D3141-3",
    ]
    assert report.pages_without_article == (3,)
    assert report.empty_articles == () and report.duplicate_articles == ()


def test_article_text_is_kept_as_written_without_the_header(tmp_path: Path) -> None:
    pdf = write_synthetic_legal_pdf(tmp_path / "code.pdf")

    report = PARSER.parse(FileTextExtractor().extract(pdf), default_version=None)

    first = report.articles[0]
    assert first.text == "(synthetique) Premier article de test sur le contrat."


def test_hierarchy_and_document_version_are_read_from_the_document(tmp_path: Path) -> None:
    pdf = write_synthetic_legal_pdf(tmp_path / "code.pdf")

    report = PARSER.parse(FileTextExtractor().extract(pdf), default_version=date(2000, 1, 1))

    first = report.articles[0]
    assert first.hierarchy == ("Livre II : Texte de test", "Titre II : Chapitre de test")
    assert first.version == date(2024, 1, 1)


def test_default_version_is_used_when_the_document_has_none() -> None:
    report = PARSER.parse(extracted("Article L1221-1\n\nTexte."), default_version=date(2020, 5, 1))

    assert report.articles[0].version == date(2020, 5, 1)


def test_version_is_none_without_date_or_parameter() -> None:
    report = PARSER.parse(extracted("Article L1221-1\n\nTexte."), default_version=None)

    assert report.articles[0].version is None


def test_dotted_number_is_normalized() -> None:
    report = PARSER.parse(extracted("Article L. 1221-1 : Texte."), default_version=None)

    assert report.articles[0].number == "L1221-1"
    assert report.articles[0].text == "Texte."


def test_bare_number_alone_starts_an_article() -> None:
    report = PARSER.parse(extracted("L1221-1\n\nTexte de l'article."), default_version=None)

    assert [a.number for a in report.articles] == ["L1221-1"]


def test_reference_inside_a_sentence_is_not_an_article() -> None:
    text = "Article L1221-1\n\nVoir l'article L1221-2 du meme code."

    report = PARSER.parse(extracted(text), default_version=None)

    assert [a.number for a in report.articles] == ["L1221-1"]


def test_empty_article_is_reported_and_not_returned() -> None:
    report = PARSER.parse(
        extracted("Article L1221-1\n\nArticle L1221-2\n\nTexte."), default_version=None
    )

    assert report.empty_articles == ("L1221-1",)
    assert [a.number for a in report.articles] == ["L1221-2"]


def test_duplicate_article_is_reported_and_the_first_is_kept() -> None:
    text = "Article L1221-1\n\nPremier.\n\nArticle L1221-1\n\nSecond."

    report = PARSER.parse(extracted(text), default_version=None)

    assert report.duplicate_articles == ("L1221-1",)
    assert report.articles[0].text == "Premier."


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("1er mai 2008", date(2008, 5, 1)),
        ("12 décembre 2023", date(2023, 12, 12)),
        ("01/02/2024", date(2024, 2, 1)),
        ("2024-03-04", date(2024, 3, 4)),
        ("31 février 2024", None),
        ("aucune date", None),
    ],
)
def test_french_dates(text: str, expected: date | None) -> None:
    assert parse_french_date(text) == expected
