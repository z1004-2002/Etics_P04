import logging
from pathlib import Path

import pytest

from etics.application.errors import ConfigurationError
from etics.domain.entities import Clause, Contract
from etics.domain.value_objects import ToxicityLevel, ToxicityType
from etics.infrastructure.detection_config import load_rules_detector

SHIPPED = Path(__file__).resolve().parents[3] / "config" / "detection.yaml"

ENABLED = """
rules:
  trial_period:
    max_days: 30
    level: 55
    toxicity_type: toxique_juridiquement
    anchor_pattern: "essai"
  non_compete_without_compensation:
    non_compete_pattern: "non[- ]?concurrence"
    compensation_pattern: "contrepartie"
    level: 80
    toxicity_type: toxique_juridiquement
  non_compete_duration:
    non_compete_pattern: "non[- ]?concurrence"
    max_months: 12
    level: 60
    toxicity_type: toxique_moralement
"""


def test_shipped_config_flags_a_non_compete_without_compensation() -> None:
    detector = load_rules_detector(SHIPPED)

    result = detector.detect(Clause(1, "Clause de non-concurrence pendant deux ans."))

    assert result.toxicity_type is ToxicityType.LEGALLY_TOXIC


def test_shipped_config_has_no_legal_threshold_and_disables_those_rules(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.WARNING):
        detector = load_rules_detector(SHIPPED)

    contract = Contract(trial_period_days=365)
    result = detector.detect(Clause(1, "Une période d'essai est prévue."), contract=contract)
    assert result.toxicity_type is ToxicityType.HEALTHY
    assert "periode_essai_excessive" in caplog.text
    assert "non_concurrence_duree_excessive" in caplog.text


def test_thresholds_from_the_file_activate_the_rules(tmp_path: Path) -> None:
    path = tmp_path / "detection.yaml"
    path.write_text(ENABLED, encoding="utf-8")
    detector = load_rules_detector(path)

    trial = detector.detect(
        Clause(1, "Période d'essai de longue durée."), contract=Contract(trial_period_days=90)
    )
    long_compete = detector.detect(Clause(2, "Non-concurrence de 3 ans avec contrepartie."))

    assert trial.level == ToxicityLevel(55)
    assert long_compete.level == ToxicityLevel(60)


def test_unknown_toxicity_type_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "detection.yaml"
    path.write_text(ENABLED.replace("toxique_moralement", "inconnu"), encoding="utf-8")

    with pytest.raises(ConfigurationError, match="inconnu"):
        load_rules_detector(path)


def test_missing_file_is_a_configuration_error(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError):
        load_rules_detector(tmp_path / "absent.yaml")
