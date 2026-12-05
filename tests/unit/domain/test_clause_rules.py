from etics.domain.entities import Clause
from etics.domain.services.clause_rules import (
    NonCompeteDurationRule,
    NonCompeteWithoutCompensationRule,
)
from etics.domain.value_objects import ClauseType, ToxicityLevel, ToxicityType

PATTERN = "non[- ]?concurrence"
LEVEL = ToxicityLevel(80)


def compensation_rule() -> NonCompeteWithoutCompensationRule:
    return NonCompeteWithoutCompensationRule(
        PATTERN, "contrepartie|indemnit", ToxicityType.LEGALLY_TOXIC, LEVEL
    )


def duration_rule(max_months: int = 12) -> NonCompeteDurationRule:
    return NonCompeteDurationRule(PATTERN, max_months, ToxicityType.MORALLY_TOXIC, LEVEL)


def test_non_compete_without_compensation_is_flagged() -> None:
    clause = Clause(1, "Clause de non-concurrence de deux ans sur tout le territoire.")

    finding = compensation_rule().evaluate(clause)

    assert finding is not None
    assert finding.level == LEVEL
    assert finding.toxicity_type is ToxicityType.LEGALLY_TOXIC


def test_non_compete_with_compensation_is_not_flagged() -> None:
    clause = Clause(1, "Non-concurrence de six mois, avec une contrepartie financière mensuelle.")

    assert compensation_rule().evaluate(clause) is None


def test_clause_type_alone_identifies_a_non_compete() -> None:
    clause = Clause(
        1, "Le salarié ne travaillera pas pour un concurrent.", clause_type=ClauseType.NON_COMPETE
    )

    assert compensation_rule().evaluate(clause) is not None


def test_other_clauses_are_ignored() -> None:
    clause = Clause(1, "Le salarié est tenu à la confidentialité.")

    assert compensation_rule().evaluate(clause) is None
    assert duration_rule().evaluate(clause) is None


def test_duration_above_the_parameter_is_flagged_and_years_are_converted() -> None:
    clause = Clause(1, "Non-concurrence pendant 2 ans après la rupture.")

    finding = duration_rule(max_months=12).evaluate(clause)

    assert finding is not None
    assert "24 mois" in finding.message


def test_duration_within_the_parameter_is_not_flagged() -> None:
    clause = Clause(1, "Non-concurrence pendant 6 mois après la rupture.")

    assert duration_rule(max_months=12).evaluate(clause) is None
