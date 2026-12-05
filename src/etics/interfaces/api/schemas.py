"""Schémas de réponse de l'API `/api/v1` : stables, versionnés (toute rupture = nouvelle version).

Les textes exposés sont les textes anonymisés. Chaque résultat de détection porte sa
traçabilité (`source`, `modele`, `prompt_version`).
"""

from typing import Any

from pydantic import BaseModel, Field

from etics.application.dto import IngestItem
from etics.application.evaluation import EvaluationReport, GroupMetrics, MethodEvaluation
from etics.application.read_models import (
    AssessmentView,
    ClauseWithAssessments,
    DocumentDetail,
    DocumentSummary,
    HealthReport,
    MethodVerdict,
)
from etics.domain.entities import ToxicityAssessment
from etics.domain.services.metrics import ConfusionMatrix
from etics.domain.value_objects import ToxicityType


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorOut(BaseModel):
    """Format d'erreur uniforme de l'API."""

    error: ErrorBody


class DocumentSummaryOut(BaseModel):
    id: int
    filename: str
    contract_type: str | None
    split: str | None
    label_dataset: str | None = Field(description="Étiquette de dossier (jamais de clause).")
    origin: str | None
    max_level: int | None = Field(description="Niveau maximum des clauses, 0-100.")
    predicted_toxic: bool | None = Field(description="Verdict prédit ; `null` sans détection.")
    completeness_pct: float | None


class DocumentPageOut(BaseModel):
    items: list[DocumentSummaryOut]
    total: int
    limit: int
    offset: int


class DocumentDetailOut(BaseModel):
    id: int
    filename: str
    contract_type: str | None
    origin: str | None
    split: str | None
    label_dataset: str | None
    file_format: str
    nb_pages: int | None
    contract: dict[str, Any] | None = Field(
        description="Champs du contrat ; les citations sont dans `contract.details.citations`."
    )


class AssessmentOut(BaseModel):
    source: str
    modele: str
    prompt_version: str
    toxicity_type: str
    level: int
    justification: str
    cited_sources: list[str]
    is_gold: bool
    annotator: str | None


class ClauseOut(BaseModel):
    id: int
    position: int
    title: str | None
    type: str | None
    text: str
    assessments: list[AssessmentOut]


class VerdictOut(BaseModel):
    source: str
    modele: str
    prompt_version: str
    max_level: int
    mean_level: float
    nb_flagged: int
    nb_clauses: int
    is_toxic: bool


class VerdictsOut(BaseModel):
    document_id: int
    verdicts: list[VerdictOut]


class ReviewIn(BaseModel):
    toxicity_type: ToxicityType
    level: int = Field(ge=0, le=100)
    comment: str = Field(default="", max_length=2000)
    annotator: str | None = Field(default=None, max_length=100)


class ReviewOut(AssessmentOut):
    clause_id: int


class ConfusionOut(BaseModel):
    tp: int
    fp: int
    fn: int
    tn: int
    precision: float | None
    recall: float | None
    f1: float | None
    accuracy: float | None


class GroupMetricsOut(BaseModel):
    name: str
    confusion: ConfusionOut


class MethodMetricsOut(BaseModel):
    source: str
    modele: str
    prompt_version: str
    documents_scored: int
    documents_in_split: int
    threshold: int | None = Field(description="Seuil choisi sur `dev`, appliqué tel quel.")
    confusion: ConfusionOut | None
    roc_auc: float | None
    pr_auc: float | None
    by_origin: list[GroupMetricsOut]
    by_contract_type: list[GroupMetricsOut]


class MetricsOut(BaseModel):
    split: str
    min_precision: float
    methods: list[MethodMetricsOut]


class AnalysisOut(BaseModel):
    status: str
    document_id: int | None
    message: str
    warning: str


class UploadOut(BaseModel):
    status: str
    filename: str
    sha256: str
    analysis: AnalysisOut | None = None


class LlmHealthOut(BaseModel):
    backend: str
    model: str
    max_calls_per_run: int
    token_budget: int


class HealthOut(BaseModel):
    status: str
    database: str
    llm: LlmHealthOut


def summary_out(item: DocumentSummary, predicted_toxic: bool | None) -> DocumentSummaryOut:
    return DocumentSummaryOut(
        id=item.document_id,
        filename=item.filename,
        contract_type=item.contract_type,
        split=item.split,
        label_dataset=item.label_dataset,
        origin=item.origin,
        max_level=item.max_level,
        predicted_toxic=predicted_toxic,
        completeness_pct=item.completeness_pct,
    )


def detail_out(item: DocumentDetail) -> DocumentDetailOut:
    return DocumentDetailOut(
        id=item.document_id,
        filename=item.filename,
        contract_type=item.contract_type,
        origin=item.origin,
        split=item.split,
        label_dataset=item.label_dataset,
        file_format=item.file_format,
        nb_pages=item.nb_pages,
        contract=dict(item.contract) if item.contract is not None else None,
    )


def assessment_out(item: AssessmentView) -> AssessmentOut:
    return AssessmentOut(
        source=item.source,
        modele=item.model,
        prompt_version=item.prompt_version,
        toxicity_type=item.toxicity_type,
        level=item.level,
        justification=item.justification,
        cited_sources=list(item.cited_sources),
        is_gold=item.is_gold,
        annotator=item.annotator,
    )


def clause_out(item: ClauseWithAssessments) -> ClauseOut:
    clause = item.clause
    return ClauseOut(
        id=clause.clause_id,
        position=clause.position,
        title=clause.title,
        type=clause.clause_type,
        text=clause.text,
        assessments=[assessment_out(a) for a in item.assessments],
    )


def verdict_out(item: MethodVerdict) -> VerdictOut:
    row = item.row
    return VerdictOut(
        source=row.source,
        modele=row.model,
        prompt_version=row.prompt_version,
        max_level=row.max_level,
        mean_level=row.mean_level,
        nb_flagged=row.nb_flagged,
        nb_clauses=row.nb_clauses,
        is_toxic=item.is_toxic,
    )


def review_out(assessment: ToxicityAssessment) -> ReviewOut:
    return ReviewOut(
        clause_id=assessment.clause_id,
        source=assessment.source.value,
        modele=assessment.model,
        prompt_version=assessment.prompt_version,
        toxicity_type=assessment.toxicity_type.value,
        level=assessment.level.value,
        justification=assessment.justification,
        cited_sources=list(assessment.cited_sources),
        is_gold=assessment.is_gold,
        annotator=assessment.annotator,
    )


def _confusion_out(matrix: ConfusionMatrix) -> ConfusionOut:
    return ConfusionOut(
        tp=matrix.tp,
        fp=matrix.fp,
        fn=matrix.fn,
        tn=matrix.tn,
        precision=matrix.precision,
        recall=matrix.recall,
        f1=matrix.f1,
        accuracy=matrix.accuracy,
    )


def _group_out(group: GroupMetrics) -> GroupMetricsOut:
    return GroupMetricsOut(name=group.name, confusion=_confusion_out(group.confusion))


def _method_metrics_out(item: MethodEvaluation) -> MethodMetricsOut:
    return MethodMetricsOut(
        source=item.method.source,
        modele=item.method.model,
        prompt_version=item.method.prompt_version,
        documents_scored=item.nb_scored,
        documents_in_split=item.nb_in_split,
        threshold=item.threshold,
        confusion=_confusion_out(item.confusion) if item.confusion else None,
        roc_auc=item.roc_auc,
        pr_auc=item.pr_auc,
        by_origin=[_group_out(g) for g in item.by_origin],
        by_contract_type=[_group_out(g) for g in item.by_contract_type],
    )


def metrics_out(report: EvaluationReport) -> MetricsOut:
    return MetricsOut(
        split=report.split.value,
        min_precision=report.min_precision,
        methods=[_method_metrics_out(m) for m in report.methods],
    )


def analysis_out(item: IngestItem) -> AnalysisOut:
    return AnalysisOut(
        status=item.status.value,
        document_id=item.document_id,
        message=item.reason or "",
        warning=item.warning or "",
    )


def health_out(report: HealthReport) -> HealthOut:
    return HealthOut(
        status=report.status,
        database=report.database,
        llm=LlmHealthOut(
            backend=report.llm_backend,
            model=report.llm_model,
            max_calls_per_run=report.llm_max_calls_per_run,
            token_budget=report.llm_token_budget,
        ),
    )
