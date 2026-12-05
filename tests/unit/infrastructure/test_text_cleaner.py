from etics.infrastructure.extraction.text_cleaner import clean_pages


def test_repeated_header_and_footer_with_page_numbers_are_removed() -> None:
    pages = [
        "ACME - Contrat\nCorps un.\nPage 1 / 3",
        "ACME - Contrat\nCorps deux.\nPage 2 / 3",
        "ACME - Contrat\nCorps trois.\nPage 3 / 3",
    ]

    text = clean_pages(pages)

    assert "ACME" not in text
    assert "Page" not in text
    assert "Corps un." in text


def test_line_unique_to_one_page_is_kept() -> None:
    pages = ["Titre unique\nCorps un.", "Autre ligne\nCorps deux."]

    assert "Titre unique" in clean_pages(pages)


def test_single_page_document_keeps_its_edges() -> None:
    assert clean_pages(["En-tête\nCorps."]).startswith("En-tête")


def test_hyphenated_word_at_line_end_is_rejoined() -> None:
    assert clean_pages(["Il exercera ses fonc-\ntions ici."]) == "Il exercera ses fonctions ici."


def test_hyphen_before_uppercase_or_digit_is_kept() -> None:
    assert clean_pages(["Article 1 -\nSuite"]) == "Article 1 -\n\nSuite"


def test_wrapped_lines_are_joined_into_one_paragraph() -> None:
    assert clean_pages(["Le salarié exerce\nses fonctions\nau siège."]) == (
        "Le salarié exerce ses fonctions au siège."
    )


def test_heading_and_numbered_items_start_new_paragraphs() -> None:
    text = clean_pages(["Article 1 - Objet\nLe contrat porte sur ceci.\n2. Autre point"])

    assert text.split("\n\n") == [
        "Article 1 - Objet",
        "Le contrat porte sur ceci.",
        "2. Autre point",
    ]


def test_spaces_are_normalized() -> None:
    assert clean_pages(["a   b\u00a0c"]) == "a b c"


def test_empty_pages_give_empty_text() -> None:
    assert clean_pages(["", "  \n "]) == ""


def test_article_headings_on_several_pages_are_not_mistaken_for_running_headers() -> None:
    pages = ["Article 1\nTexte un.", "Article 2\nTexte deux.", "Article 3\nTexte trois."]

    text = clean_pages(pages)

    assert all(f"Article {n}" in text for n in (1, 2, 3))
