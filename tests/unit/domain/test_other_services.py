from decimal import Decimal

import pytest

from etics.domain.entities import Contract
from etics.domain.errors import InvalidValueError
from etics.domain.services.contract_rules import TrialPeriodRule
from etics.domain.services.document_verdict import MaxLevelPolicy
from etics.domain.services.smic_ratio import SmicRatio
from etics.domain.value_objects import ToxicityLevel, ToxicityType


def test_smic_ratio_divides_by_reference() -> None:
    assert SmicRatio().compute(Decimal("12"), Decimal("10")) == Decimal("1.2")


def test_smic_ratio_rejects_non_positive_reference() -> None:
    with pytest.raises(InvalidValueError):
        SmicRatio().compute(Decimal("12"), Decimal("0"))


def test_max_level_policy_uses_highest_clause_level() -> None:
    verdict = MaxLevelPolicy(threshold=50).decide([ToxicityLevel(10), ToxicityLevel(60)])

    assert verdict.level == ToxicityLevel(60)
    assert verdict.is_toxic


def test_max_level_policy_below_threshold_is_not_toxic() -> None:
    assert not MaxLevelPolicy(threshold=50).decide([ToxicityLevel(49)]).is_toxic


def test_max_level_policy_without_clauses_is_level_zero() -> None:
    verdict = MaxLevelPolicy(threshold=50).decide([])

    assert verdict.level == ToxicityLevel(0)
    assert not verdict.is_toxic


def test_trial_period_rule_flags_excess() -> None:
    rule = TrialPeriodRule(max_days=60, level=ToxicityLevel(80))

    finding = rule.evaluate(Contract(trial_period_days=90))

    assert finding is not None
    assert finding.toxicity_type is ToxicityType.LEGALLY_TOXIC


@pytest.mark.parametrize("days", [None, 60, 10])
def test_trial_period_rule_silent_when_unknown_or_within_max(days: int | None) -> None:
    rule = TrialPeriodRule(max_days=60, level=ToxicityLevel(80))

    assert rule.evaluate(Contract(trial_period_days=days)) is None
