"""Détection sur un split donné (jamais sur tout le corpus), tous niveaux confondus."""

import dataclasses
import logging
from collections.abc import Sequence

from etics.application.dto import (
    ClauseFinding,
    DetectionDocument,
    DetectionReport,
    DocumentDetection,
)
from etics.application.errors import LLMBudgetExceededError, NotFoundError
from etics.application.ports.detection_repository import DetectionRepository
from etics.application.ports.repositories import ToxicityRepository
from etics.application.ports.toxicity_detector import DocumentDetector
from etics.domain.entities import ToxicityAssessment
from etics.domain.services.document_verdict import DocumentVerdictPolicy
from etics.domain.value_objects import Split, ToxicityType

logger = logging.getLogger(__name__)


class DetectToxicity:
    """Un résultat existant (clause, source, modèle, version) n'est jamais réécrit en base."""

    def __init__(
        self,
        *,
        repository: DetectionRepository,
        toxicity: ToxicityRepository,
        detector: DocumentDetector,
        policy: DocumentVerdictPolicy,
    ) -> None:
        self._repository = repository
        self._toxicity = toxicity
        self._detector = detector
        self._policy = policy

    def execute(
        self, split: Split, *, dry_run: bool = False, max_clauses: int | None = None
    ) -> DetectionReport:
        documents = self._repository.documents_in_split(split)
        if not documents:
            raise NotFoundError(f"Aucun document dans le split `{split.value}`.")
        already_scored = self._repository.scored_document_ids(
            split, self._detector.source, self._detector.model, self._detector.prompt_version
        )
        pending = [d for d in documents if d.document_id not in already_scored]
        nb_skipped = len(documents) - len(pending)
        limited, truncated = _limit(pending, max_clauses)
        method = self._detector.source.value
        if dry_run:
            summary = tuple(
                DocumentDetection(d.document_id, d.filename, d.label_dataset, len(d.clauses), 0)
                for d in limited
            )
            plan = self._detector.plan(limited)
            return DetectionReport(
                method, split, summary, plan=plan, dry_run=True, nb_skipped=nb_skipped
            )
        results: list[DocumentDetection] = []
        stopped: str | None = None
        for document in limited:
            try:
                results.append(
                    self._detect_one(document, complete=document.document_id not in truncated)
                )
            except LLMBudgetExceededError as error:
                stopped = str(error)
                logger.warning("Arrêt de la détection : %s", error)
                break
        return DetectionReport(
            method, split, tuple(results), stopped_reason=stopped, nb_skipped=nb_skipped
        )

    def execute_document(self, document_id: int) -> DocumentDetection:
        """Détection immédiate d'un document précis, hors split (ex. document importé)."""
        document = self._repository.document_by_id(document_id)
        if document is None:
            raise NotFoundError(f"Document introuvable : {document_id}.")
        return self._detect_one(document, complete=True)

    def _detect_one(self, document: DetectionDocument, *, complete: bool) -> DocumentDetection:
        outcomes = self._detector.detect_document(document)
        assessments: list[ToxicityAssessment] = []
        findings: list[ClauseFinding] = []
        failures: list[str] = []
        for clause, outcome in zip(document.clauses, outcomes, strict=True):
            if outcome.detection is None or clause.clause_id is None:
                failures.append(outcome.failure or f"clause {clause.position} sans identifiant")
                continue
            detection = outcome.detection
            assessments.append(
                ToxicityAssessment(
                    clause_id=clause.clause_id,
                    source=self._detector.source,
                    toxicity_type=detection.toxicity_type,
                    level=detection.level,
                    justification=detection.justification,
                    model=self._detector.model,
                    prompt_version=self._detector.prompt_version,
                    cited_sources=detection.cited_sources,
                )
            )
            if detection.toxicity_type != ToxicityType.HEALTHY:
                findings.append(
                    ClauseFinding(
                        position=clause.position,
                        toxicity_type=detection.toxicity_type,
                        level=detection.level.value,
                        justification=detection.justification,
                    )
                )
        self._toxicity.save(assessments)
        verdict = None
        if complete and not failures and assessments:
            verdict = self._policy.decide([a.level for a in assessments])
        return DocumentDetection(
            document_id=document.document_id,
            filename=document.filename,
            label_dataset=document.label_dataset,
            nb_clauses=len(document.clauses),
            nb_saved=len(assessments),
            failures=tuple(failures),
            verdict_level=verdict.level.value if verdict else None,
            verdict_is_toxic=verdict.is_toxic if verdict else None,
            findings=tuple(findings),
        )


def _limit(
    documents: Sequence[DetectionDocument], max_clauses: int | None
) -> tuple[list[DetectionDocument], set[int]]:
    """Garde au plus `max_clauses` clauses ; les documents coupés n'auront pas de verdict."""
    if max_clauses is None:
        return list(documents), set()
    kept: list[DetectionDocument] = []
    truncated: set[int] = set()
    remaining = max_clauses
    for document in documents:
        if remaining <= 0:
            break
        shown = document
        if len(document.clauses) > remaining:
            truncated.add(document.document_id)
            shown = dataclasses.replace(document, clauses=document.clauses[:remaining])
        remaining -= len(shown.clauses)
        kept.append(shown)
    return kept, truncated
