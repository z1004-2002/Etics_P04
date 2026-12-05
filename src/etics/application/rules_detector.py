"""Niveau 1 : détecteur à règles (clause et champs du contrat), sans apprentissage ni LLM."""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from etics.application.dto import ClauseDetection
from etics.domain.entities import Clause, Contract
from etics.domain.services.clause_rules import ClauseRule
from etics.domain.services.contract_rules import ContractRule, RuleFinding
from etics.domain.value_objects import AssessmentSource, ToxicityLevel, ToxicityType


@dataclass(frozen=True)
class AnchoredContractRule:
    """Règle sur un champ du contrat, rattachée aux clauses dont le texte contient l'ancre."""

    rule: ContractRule
    anchor_pattern: str


class RulesDetector:
    """Implémente `ToxicityDetector` ; le constat le plus grave de la clause l'emporte."""

    source = AssessmentSource.RULES
    model = ""
    prompt_version = ""

    def __init__(
        self,
        *,
        clause_rules: Sequence[ClauseRule] = (),
        contract_rules: Sequence[AnchoredContractRule] = (),
    ) -> None:
        self._clause_rules = tuple(clause_rules)
        self._contract_rules = tuple(contract_rules)

    def detect(self, clause: Clause, *, contract: Contract | None = None) -> ClauseDetection:
        findings = [f for rule in self._clause_rules if (f := rule.evaluate(clause)) is not None]
        if contract is not None:
            findings += self._contract_findings(clause, contract)
        if not findings:
            return ClauseDetection(
                ToxicityType.HEALTHY, ToxicityLevel(0), "Aucune règle de détection déclenchée."
            )
        worst = max(findings, key=lambda finding: finding.level)
        text = " ".join(f"[{f.rule_name}] {f.message}" for f in findings)
        return ClauseDetection(worst.toxicity_type, worst.level, text)

    def _contract_findings(self, clause: Clause, contract: Contract) -> list[RuleFinding]:
        anchored = (
            bound
            for bound in self._contract_rules
            if re.search(bound.anchor_pattern, clause.text, re.IGNORECASE)
        )
        return [f for bound in anchored if (f := bound.rule.evaluate(contract)) is not None]
