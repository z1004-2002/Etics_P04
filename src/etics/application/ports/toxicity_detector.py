"""Ports de détection : clause (niveaux 1 et 3) et document (niveau 2)."""

from collections.abc import Sequence
from typing import Protocol

from etics.application.dto import (
    ClauseDetection,
    ClauseOutcome,
    DetectionDocument,
    DetectionPlan,
    DocumentScore,
)
from etics.domain.entities import Clause, Contract
from etics.domain.value_objects import AssessmentSource


class ToxicityDetector(Protocol):
    """Clause → type, niveau, justification ; `contract` sert aux règles sur les champs."""

    source: AssessmentSource
    model: str
    prompt_version: str

    def detect(self, clause: Clause, *, contract: Contract | None = None) -> ClauseDetection: ...


class DocumentClassifier(Protocol):
    """Document → score, appris sur des étiquettes de document."""

    model: str

    def classify(self, clauses: Sequence[Clause]) -> DocumentScore: ...


class DocumentDetector(Protocol):
    """Ce que `DetectToxicity` exécute sur un document, quel que soit le niveau."""

    source: AssessmentSource
    model: str
    prompt_version: str

    def detect_document(self, document: DetectionDocument) -> list[ClauseOutcome]: ...

    def plan(self, documents: Sequence[DetectionDocument]) -> DetectionPlan | None:
        """Estimation sans appel pour un détecteur LLM ; `None` sinon."""
        ...
