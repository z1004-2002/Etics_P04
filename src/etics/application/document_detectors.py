"""Adaptateurs : un détecteur de clause ou un classifieur de document → `DocumentDetector`."""

from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from etics.application.dto import (
    ClauseDetection,
    ClauseOutcome,
    DetectionDocument,
    DetectionPlan,
)
from etics.application.errors import DetectionRejectedError
from etics.application.ports.toxicity_detector import DocumentClassifier, ToxicityDetector
from etics.domain.entities import Clause
from etics.domain.value_objects import (
    MAX_LEVEL,
    AssessmentSource,
    ToxicityLevel,
    ToxicityType,
)


@runtime_checkable
class ClausePlanner(Protocol):
    def plan(self, clauses: Sequence[Clause]) -> DetectionPlan: ...


class PerClauseDocumentDetector:
    """Applique un `ToxicityDetector` à chaque clause ; une clause rejetée n'arrête pas le reste."""

    def __init__(self, detector: ToxicityDetector) -> None:
        self._detector = detector
        self.source = detector.source
        self.model = detector.model
        self.prompt_version = detector.prompt_version

    def detect_document(self, document: DetectionDocument) -> list[ClauseOutcome]:
        outcomes: list[ClauseOutcome] = []
        for clause in document.clauses:
            try:
                detection = self._detector.detect(clause, contract=document.contract)
            except DetectionRejectedError as error:
                outcomes.append(ClauseOutcome(failure=f"clause {clause.position} : {error}"))
            else:
                outcomes.append(ClauseOutcome(detection=detection))
        return outcomes

    def plan(self, documents: Sequence[DetectionDocument]) -> DetectionPlan | None:
        if not isinstance(self._detector, ClausePlanner):
            return None
        return self._detector.plan([clause for d in documents for clause in d.clauses])


class ClassifierDocumentDetector:
    """Écrit le score du document sur chacune de ses clauses (le classifieur est binaire).

    Le niveau d'une clause est donc le score du document, pas un jugement sur la clause ; le
    type « moralement toxique » est le moins engageant, le classifieur ne distinguant pas le droit.
    """

    source = AssessmentSource.EMBEDDINGS_ML
    prompt_version = ""

    def __init__(self, classifier: DocumentClassifier) -> None:
        self._classifier = classifier
        self.model = classifier.model

    def detect_document(self, document: DetectionDocument) -> list[ClauseOutcome]:
        if not document.clauses:
            return []
        result = self._classifier.classify(document.clauses)
        level = ToxicityLevel(round(result.score * MAX_LEVEL))
        toxicity_type = ToxicityType.MORALLY_TOXIC if result.is_toxic else ToxicityType.HEALTHY
        detection = ClauseDetection(
            toxicity_type,
            level,
            f"Score du document : {result.score:.2f} (non attribuable à cette clause seule).",
        )
        return [ClauseOutcome(detection=detection) for _ in document.clauses]

    def plan(self, documents: Sequence[DetectionDocument]) -> DetectionPlan | None:
        return None
