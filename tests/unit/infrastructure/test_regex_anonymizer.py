import pytest

from etics.infrastructure.extraction.regex_anonymizer import RegexAnonymizer

anonymizer = RegexAnonymizer()


@pytest.mark.parametrize(
    ("raw", "tag"),
    [
        ("écrire à paul.durand@example.org demain", "[EMAIL]"),
        ("appeler le 06 12 34 56 78 ce soir", "[TEL]"),
        ("appeler le +33 6 12 34 56 78 ce soir", "[TEL]"),
        ("appeler le 01.23.45.67.89", "[TEL]"),
        ("compte FR76 3000 6000 0112 3456 7890 189 ouvert", "[IBAN]"),
        ("numéro 1 85 05 78 006 084 36 inscrit", "[NUM_SECU]"),
    ],
)
def test_personal_data_is_replaced_by_a_tag(raw: str, tag: str) -> None:
    result = anonymizer.anonymize(raw).text

    assert tag in result


@pytest.mark.parametrize(
    "secret",
    ["paul.durand@example.org", "06 12 34 56 78", "3000 6000", "85 05 78"],
)
def test_original_value_disappears(secret: str) -> None:
    raw = (
        "paul.durand@example.org / 06 12 34 56 78 / FR76 3000 6000 0112 3456 7890 189 / "
        "1 85 05 78 006 084 36"
    )

    assert secret not in anonymizer.anonymize(raw).text


def test_civility_followed_by_name_is_masked_but_civility_kept() -> None:
    result = anonymizer.anonymize("signé par Monsieur Paul Durand et Mme Martin.").text

    assert result == "signé par Monsieur [NOM] et Mme [NOM]."


def test_civility_before_lowercase_word_is_untouched() -> None:
    assert anonymizer.anonymize("Monsieur le directeur").text == "Monsieur le directeur"


def test_known_names_are_masked_case_insensitively() -> None:
    result = RegexAnonymizer(known_names=["Jean Dupont"]).anonymize("Contrat de jean dupont.").text

    assert result == "Contrat de [NOM]."


def test_plain_contract_text_and_amounts_are_unchanged() -> None:
    text = "Le salaire est de 2 000 euros pour 35 heures, soit 151,67 heures par mois."

    assert anonymizer.anonymize(text).text == text
