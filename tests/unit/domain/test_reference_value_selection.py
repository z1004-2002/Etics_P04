from datetime import date
from decimal import Decimal

from etics.domain.entities import LegalReference
from etics.domain.services.reference_value_selection import SelectReferenceValue

SMIC_2023 = LegalReference(
    kind="valeur",
    name="smic_horaire_brut",
    value=Decimal("11.27"),
    valid_from=date(2023, 1, 1),
    valid_to=date(2023, 4, 30),
)
SMIC_2023_MAI = LegalReference(
    kind="valeur",
    name="smic_horaire_brut",
    value=Decimal("11.52"),
    valid_from=date(2023, 5, 1),
    valid_to=None,
)
ARTICLE = LegalReference(kind="article", name="L1221-19", text="texte", valid_from=date(2023, 1, 1))

REFERENCES = (SMIC_2023, SMIC_2023_MAI, ARTICLE)


def test_selects_the_period_covering_the_date() -> None:
    selected = SelectReferenceValue().select(
        REFERENCES, name="smic_horaire_brut", as_of=date(2023, 2, 1)
    )

    assert selected == SMIC_2023


def test_selects_the_open_ended_period_after_its_start() -> None:
    selected = SelectReferenceValue().select(
        REFERENCES, name="smic_horaire_brut", as_of=date(2024, 1, 1)
    )

    assert selected == SMIC_2023_MAI


def test_returns_none_before_any_period_starts() -> None:
    selected = SelectReferenceValue().select(
        REFERENCES, name="smic_horaire_brut", as_of=date(2020, 1, 1)
    )

    assert selected is None


def test_ignores_articles_and_other_names() -> None:
    selected = SelectReferenceValue().select(REFERENCES, name="inconnu", as_of=date(2023, 6, 1))

    assert selected is None


def test_picks_the_most_recent_period_when_several_cover_the_date() -> None:
    older = LegalReference(
        kind="valeur", name="x", value=Decimal("1"), valid_from=date(2020, 1, 1), valid_to=None
    )
    newer = LegalReference(
        kind="valeur", name="x", value=Decimal("2"), valid_from=date(2021, 1, 1), valid_to=None
    )

    selected = SelectReferenceValue().select((older, newer), name="x", as_of=date(2022, 1, 1))

    assert selected == newer
