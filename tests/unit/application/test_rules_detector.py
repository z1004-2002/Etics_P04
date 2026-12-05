from etics.application.rules_detector import AnchoredContractRule, RulesDetector
from etics.domain.entities import Clause, Contract
from etics.domain.services.clause_rules import NonCompeteWithoutCompensationRule
from etics.domain.services.contract_rules import TrialPeriodRule
from etics.domain.value_objects import AssessmentSource, ToxicityLevel, ToxicityType


def detector(trial_level: int = 60, compete_level: int = 80) -> RulesDetector:
    return RulesDetector(
        clause_rules=[
            NonCompeteWithoutCompensationRule(
                "non[- ]?concurrence",
                "contrepartie",
                ToxicityType.LEGALLY_TOXIC,
                ToxicityLevel(compete_level),
            )
        ],
        contract_rules=[
            AnchoredContractRule(
                TrialPeriodRule(max_days=30, level=ToxicityLevel(trial_level)), "essai"
            )
        ],
    )


def test_clause_without_any_finding_is_healthy_at_level_zero() -> None:
    result = detector().detect(Clause(1, "Le salarié travaille 35 heures par semaine."))

    assert result.toxicity_type is ToxicityType.HEALTHY
    assert result.level == ToxicityLevel(0)


def test_clause_rule_gives_type_level_and_justification() -> None:
    result = detector().detect(Clause(1, "Clause de non-concurrence de deux ans."))

    assert result.toxicity_type is ToxicityType.LEGALLY_TOXIC
    assert result.level == ToxicityLevel(80)
    assert "non_concurrence_sans_contrepartie" in result.justification


def test_contract_rule_applies_to_the_clause_matching_its_anchor() -> None:
    contract = Contract(trial_period_days=90)

    result = detector().detect(Clause(1, "Une période d'essai est prévue."), contract=contract)

    assert result.level == ToxicityLevel(60)
    assert "periode_essai_excessive" in result.justification


def test_contract_rule_ignores_clauses_without_the_anchor() -> None:
    contract = Contract(trial_period_days=90)

    result = detector().detect(Clause(1, "Le salaire est versé mensuellement."), contract=contract)

    assert result.toxicity_type is ToxicityType.HEALTHY


def test_the_worst_finding_decides_the_level() -> None:
    clause = Clause(1, "Non-concurrence pendant la période d'essai.")

    result = detector(trial_level=90).detect(clause, contract=Contract(trial_period_days=90))

    assert result.level == ToxicityLevel(90)


def test_detector_declares_its_source_without_model() -> None:
    assert detector().source is AssessmentSource.RULES
    assert detector().model == ""
