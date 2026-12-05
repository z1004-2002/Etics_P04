"""Lecture de `config/detection.yaml` et construction du détecteur à règles."""

import logging
from pathlib import Path
from typing import Any

import yaml

from etics.application.errors import ConfigurationError
from etics.application.rules_detector import AnchoredContractRule, RulesDetector
from etics.domain.services.clause_rules import (
    ClauseRule,
    NonCompeteDurationRule,
    NonCompeteWithoutCompensationRule,
)
from etics.domain.services.contract_rules import TrialPeriodRule
from etics.domain.value_objects import ToxicityLevel, ToxicityType

logger = logging.getLogger(__name__)


def load_rules_detector(path: Path) -> RulesDetector:
    """Les règles dont le seuil est `null` sont désactivées (avertissement)."""
    try:
        raw: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as error:
        raise ConfigurationError(
            f"Configuration de détection illisible : {path} ({error})"
        ) from error
    rules: dict[str, Any] = raw.get("rules") or {}
    clause_rules: list[ClauseRule] = []
    contract_rules: list[AnchoredContractRule] = []

    trial = rules.get("trial_period") or {}
    if trial.get("max_days") is None:
        logger.warning("Règle `periode_essai_excessive` désactivée : max_days non renseigné.")
    else:
        contract_rules.append(
            AnchoredContractRule(
                TrialPeriodRule(max_days=int(trial["max_days"]), level=_level(trial)),
                anchor_pattern=str(trial["anchor_pattern"]),
            )
        )
    compensation = rules.get("non_compete_without_compensation")
    if compensation is not None:
        clause_rules.append(
            NonCompeteWithoutCompensationRule(
                non_compete_pattern=str(compensation["non_compete_pattern"]),
                compensation_pattern=str(compensation["compensation_pattern"]),
                toxicity_type=_type(compensation),
                level=_level(compensation),
            )
        )
    duration = rules.get("non_compete_duration") or {}
    if duration.get("max_months") is None:
        logger.warning("Règle `non_concurrence_duree_excessive` désactivée : max_months absent.")
    else:
        clause_rules.append(
            NonCompeteDurationRule(
                non_compete_pattern=str(duration["non_compete_pattern"]),
                max_months=int(duration["max_months"]),
                toxicity_type=_type(duration),
                level=_level(duration),
            )
        )
    return RulesDetector(clause_rules=clause_rules, contract_rules=contract_rules)


def _level(rule: dict[str, Any]) -> ToxicityLevel:
    return ToxicityLevel(int(rule["level"]))


def _type(rule: dict[str, Any]) -> ToxicityType:
    try:
        return ToxicityType(rule["toxicity_type"])
    except ValueError as error:
        raise ConfigurationError(f"Type de toxicité inconnu : {rule['toxicity_type']}") from error
