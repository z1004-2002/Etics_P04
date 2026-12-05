"""Règles de niveau 1 portant sur le texte d'une clause ; tous les paramètres sont injectés."""

import re
from dataclasses import dataclass
from typing import Protocol

from etics.domain.entities import Clause
from etics.domain.services.contract_rules import RuleFinding
from etics.domain.value_objects import ClauseType, ToxicityLevel, ToxicityType

MONTHS_PER_YEAR = 12
_DURATION = re.compile(r"(\d+)\s*(mois|ans?|années?)\b", re.IGNORECASE)


class ClauseRule(Protocol):
    """Règle : renvoie un constat, ou `None` si rien n'est à signaler."""

    @property
    def name(self) -> str: ...

    def evaluate(self, clause: Clause) -> RuleFinding | None: ...


def _is_non_compete(clause: Clause, pattern: str) -> bool:
    return clause.clause_type is ClauseType.NON_COMPETE or bool(
        re.search(pattern, clause.text, re.IGNORECASE)
    )


@dataclass(frozen=True)
class NonCompeteWithoutCompensationRule:
    """Clause de non-concurrence où aucune mention de contrepartie n'est trouvée."""

    non_compete_pattern: str
    compensation_pattern: str
    toxicity_type: ToxicityType
    level: ToxicityLevel
    name: str = "non_concurrence_sans_contrepartie"

    def evaluate(self, clause: Clause) -> RuleFinding | None:
        if not _is_non_compete(clause, self.non_compete_pattern):
            return None
        if re.search(self.compensation_pattern, clause.text, re.IGNORECASE):
            return None
        return RuleFinding(
            rule_name=self.name,
            toxicity_type=self.toxicity_type,
            level=self.level,
            message="Clause de non-concurrence sans mention de contrepartie financière.",
        )


@dataclass(frozen=True)
class NonCompeteDurationRule:
    """Durée de non-concurrence supérieure à un maximum (en mois) fourni en paramètre."""

    non_compete_pattern: str
    max_months: int
    toxicity_type: ToxicityType
    level: ToxicityLevel
    name: str = "non_concurrence_duree_excessive"

    def evaluate(self, clause: Clause) -> RuleFinding | None:
        if not _is_non_compete(clause, self.non_compete_pattern):
            return None
        longest = max((_months(m) for m in _DURATION.finditer(clause.text)), default=None)
        if longest is None or longest <= self.max_months:
            return None
        return RuleFinding(
            rule_name=self.name,
            toxicity_type=self.toxicity_type,
            level=self.level,
            message=f"Non-concurrence de {longest} mois, supérieure au maximum de "
            f"{self.max_months}.",
        )


def _months(match: re.Match[str]) -> int:
    amount = int(match.group(1))
    return amount if match.group(2).lower() == "mois" else amount * MONTHS_PER_YEAR
