import pytest

from etics.application.dto import FewshotExample
from etics.application.errors import ConfigurationError
from etics.application.fewshot import FewshotLibrary, ensure_no_leak, find_leaks
from etics.domain.value_objects import ToxicityType


def example(text: str, toxic: bool) -> FewshotExample:
    kind = ToxicityType.LEGALLY_TOXIC if toxic else ToxicityType.HEALTHY
    return FewshotExample(text, kind, 80 if toxic else 5, "Justification.")


def balanced(count: int) -> FewshotLibrary:
    examples = [example(f"clause numéro {i} distincte", toxic=i % 2 == 0) for i in range(count)]
    return FewshotLibrary(tuple(examples))


def test_library_of_twelve_balanced_examples_is_accepted() -> None:
    assert len(balanced(12).examples) == 12


def test_library_over_twelve_examples_is_refused() -> None:
    with pytest.raises(ConfigurationError, match="trop grande"):
        balanced(14)


def test_unbalanced_library_is_refused() -> None:
    examples = (example("a b c", toxic=True), example("d e f", toxic=True), example("g h i", False))

    with pytest.raises(ConfigurationError, match="déséquilibrée"):
        FewshotLibrary(examples)


def test_identical_clause_is_a_leak() -> None:
    library = FewshotLibrary(
        (
            example("Le salarié reste joignable en permanence", True),
            example("Horaires de 35 heures", False),
        )
    )

    leaks = find_leaks(library, ["le salarié reste joignable en permanence."], 0.8)

    assert [leak.clause_text for leak in leaks] == ["Le salarié reste joignable en permanence"]


def test_near_duplicate_clause_is_a_leak() -> None:
    library = FewshotLibrary(
        (
            example("le salarié reste joignable à tout moment de la semaine", True),
            example("Horaires de 35 heures", False),
        )
    )
    held_out = "le salarié reste joignable à tout moment de la journée"

    with pytest.raises(ConfigurationError, match="Fuite few-shot"):
        ensure_no_leak(library, [held_out], 0.7)


def test_unrelated_clauses_are_not_leaks() -> None:
    library = balanced(4)

    assert find_leaks(library, ["tout autre sujet sans rapport"], 0.8) == []
