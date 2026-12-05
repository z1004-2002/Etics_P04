from etics.application.dto import AnonymizedText
from etics.infrastructure.extraction.paragraph_splitter import BlankLineParagraphSplitter


def test_paragraphs_are_numbered_from_p1() -> None:
    paragraphs = BlankLineParagraphSplitter().split(AnonymizedText("un\n\ndeux\n\ntrois"))

    assert [(p.paragraph_id, p.text) for p in paragraphs] == [
        ("P1", "un"),
        ("P2", "deux"),
        ("P3", "trois"),
    ]


def test_empty_text_has_no_paragraph() -> None:
    assert BlankLineParagraphSplitter().split(AnonymizedText("")) == ()
