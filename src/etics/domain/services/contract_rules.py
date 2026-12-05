"""Règles de détection de niveau 1, appliquées aux champs du contrat."""

from dataclasses import dataclass
from typing import Protocol

from etics.domain.entities import Contract
from etics.domain.value_objects import ToxicityLevel, ToxicityType


@dataclass(frozen=True)
class RuleFinding:
    rule_name: str
    toxicity_type: ToxicityType
    level: ToxicityLevel
    message: str


class ContractRule(Protocol):
    """Règle : renvoie un constat, ou `None` si rien n'est à signaler."""

    @property
    def name(self) -> str: ...

    def evaluate(self, contract: Contract) -> RuleFinding | None: ...


@dataclass(frozen=True)
class TrialPeriodRule:
    """Période d'essai supérieure à un maximum fourni en paramètre (jamais en dur)."""

    max_days: int
    level: ToxicityLevel
    name: str = "periode_essai_excessive"

    def evaluate(self, contract: Contract) -> RuleFinding | None:
        days = contract.trial_period_days
        if days is None or days <= self.max_days:
            return None
        return RuleFinding(
            rule_name=self.name,
            toxicity_type=ToxicityType.LEGALLY_TOXIC,
            level=self.level,
            message=f"Période d'essai de {days} jours, supérieure au maximum de {self.max_days}.",
        )
