"""Objets de transfert entre cas d'usage et ports."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from pathlib import Path
from typing import Any

from etics.domain.entities import Clause, Contract, Document
from etics.domain.value_objects import (
    ContractType,
    LabelDataset,
    Split,
    ToxicityLevel,
    ToxicityType,
)


@dataclass(frozen=True)
class ExtractedText:
    """Texte brut extrait d'un fichier, avec son empreinte."""

    sha256: str
    text: str
    file_format: str
    nb_pages: int | None = None
    ocr_used: bool = False
    pages: tuple[str, ...] = ()
    """Texte brut de chaque page (avant nettoyage), pour les rapports page par page."""


@dataclass(frozen=True)
class AnonymizedText:
    """Texte dont l'anonymisation a été exécutée (seul `Anonymizer` en produit)."""

    text: str


@dataclass(frozen=True)
class Paragraph:
    """Paragraphe numéroté (`P1`, `P2`, …)."""

    paragraph_id: str
    text: str


@dataclass(frozen=True)
class AnonymizedDocument:
    """Document anonymisé et découpé : la seule entrée admise pour un LLM."""

    text: str
    paragraphs: tuple[Paragraph, ...]


@dataclass(frozen=True)
class ChatMessage:
    role: str
    content: str


@dataclass(frozen=True)
class ContractExtraction:
    """Résultat de l'extraction : clauses (texte reconstruit par le code) et champs du contrat."""

    clauses: tuple[Clause, ...]
    contract: Contract
    contract_type: ContractType | None = None
    details: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class IngestedDocument:
    """Ensemble persisté de façon atomique."""

    document: Document
    clauses: tuple[Clause, ...]
    contract: Contract
    findings: tuple["QualityFinding", ...] = ()


@dataclass(frozen=True)
class IngestRequest:
    path: Path
    label_dataset: LabelDataset | None = None


class IngestStatus(StrEnum):
    ACCEPTED = "accepte"
    DUPLICATE = "doublon"
    REJECTED = "rejete"
    PLANNED = "planifie"
    NOT_PROCESSED = "non_traite"


@dataclass(frozen=True)
class IngestOutcome:
    status: IngestStatus
    document_id: int | None = None
    reason: str | None = None
    quality: "QualityReport | None" = None  # None : extraction non exécutée (doublon, rejet LLM)


@dataclass(frozen=True)
class ClauseDetection:
    """Sortie d'un détecteur de clause, avant rattachement à une clause persistée."""

    toxicity_type: ToxicityType
    level: ToxicityLevel
    justification: str
    cited_sources: tuple[str, ...] = ()


@dataclass(frozen=True)
class DocumentScore:
    """Score de document produit par un classifieur de niveau document."""

    score: float
    is_toxic: bool


@dataclass(frozen=True)
class VectorItem:
    item_id: str
    embedding: tuple[float, ...]
    text: str
    metadata: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class VectorHit:
    item_id: str
    text: str
    score: float
    metadata: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class InspectionReport:
    """Ce que `etics inspect` affiche : métadonnées et paragraphes anonymisés."""

    sha256: str
    file_format: str
    nb_pages: int | None
    ocr_used: bool
    paragraphs: tuple[Paragraph, ...]


@dataclass(frozen=True)
class PromptTemplate:
    """Prompt versionné (ex. `extraction_v1`)."""

    version: str
    text: str


@dataclass(frozen=True)
class ExtractionPlan:
    """Simulation (`--dry-run`) : ce qu'une extraction coûterait, sans appeler le LLM."""

    model_id: str
    nb_calls: int
    nb_cached: int
    estimated_prompt_tokens: int


@dataclass(frozen=True)
class QualityFinding:
    """Constat qualité avant rattachement à un document persisté (pas encore d'identifiant)."""

    dimension: str
    rule: str
    severity: str
    message: str

    @property
    def is_blocking(self) -> bool:
        return self.severity == "bloquant"


@dataclass(frozen=True)
class QualityReport:
    findings: tuple[QualityFinding, ...]
    completeness_pct: Decimal | None
    tracked_fields: tuple[str, ...] = ()
    missing_fields: tuple[str, ...] = ()

    @property
    def blocking(self) -> tuple[QualityFinding, ...]:
        return tuple(f for f in self.findings if f.is_blocking)


@dataclass(frozen=True)
class IngestItem:
    """Résultat pour un fichier d'un dossier."""

    path: Path
    label_dataset: LabelDataset | None
    status: IngestStatus
    document_id: int | None = None
    reason: str | None = None
    warning: str | None = None
    quality: QualityReport | None = None
    detection: "DocumentDetection | None" = None


@dataclass(frozen=True)
class IngestReport:
    """Rapport d'ingestion d'un dossier ; en `dry_run`, les totaux sont des estimations."""

    items: tuple[IngestItem, ...]
    dry_run: bool = False
    model_id: str = ""
    nb_calls: int = 0
    nb_cached: int = 0
    estimated_prompt_tokens: int = 0

    def count(self, status: IngestStatus) -> int:
        return sum(1 for item in self.items if item.status is status)


@dataclass(frozen=True)
class StoredDocument:
    """Fichier brut rangé dans le dossier des nouveaux documents."""

    filename: str
    sha256: str
    already_present: bool


class UploadStatus(StrEnum):
    SAVED = "saved"
    DUPLICATE = "duplicate"
    CHECKED = "checked"


@dataclass(frozen=True)
class UploadResult:
    status: UploadStatus
    filename: str
    sha256: str


@dataclass(frozen=True)
class DetectionDocument:
    """Document relu en base pour la détection (clauses persistées, donc avec `clause_id`)."""

    document_id: int
    filename: str
    label_dataset: LabelDataset | None
    clauses: tuple[Clause, ...]
    contract: Contract | None = None


@dataclass(frozen=True)
class TrainingSample:
    """Document d'entraînement : l'étiquette est celle du document, jamais d'une clause."""

    document_id: int
    group_id: str | None
    label_dataset: LabelDataset
    clauses: tuple[Clause, ...]


@dataclass(frozen=True)
class TrainingReport:
    """Entraînement du classifieur ; la validation croisée est au niveau document."""

    nb_documents: int
    nb_toxic: int
    cv_folds: int
    cv_accuracy: float | None
    cv_f1_toxic: float | None
    model_path: Path


@dataclass(frozen=True)
class DetectionPlan:
    """Simulation (`--dry-run`) d'une détection par LLM, sans appel."""

    model_id: str
    nb_calls: int
    nb_cached: int
    estimated_prompt_tokens: int


@dataclass(frozen=True)
class ClauseOutcome:
    """Résultat d'une clause : une détection, ou le motif du rejet."""

    detection: ClauseDetection | None = None
    failure: str | None = None


@dataclass(frozen=True)
class ClauseFinding:
    """Clause jugée toxique par la méthode, pour la revue manuelle des résultats."""

    position: int
    toxicity_type: ToxicityType
    level: int
    justification: str


@dataclass(frozen=True)
class DocumentDetection:
    """Résultat d'un document ; `verdict_level` est `None` s'il est incomplet ou tronqué."""

    document_id: int
    filename: str
    label_dataset: LabelDataset | None
    nb_clauses: int
    nb_saved: int
    failures: tuple[str, ...] = ()
    verdict_level: int | None = None
    verdict_is_toxic: bool | None = None
    findings: tuple[ClauseFinding, ...] = ()


@dataclass(frozen=True)
class DetectionReport:
    method: str
    split: Split
    documents: tuple[DocumentDetection, ...]
    plan: DetectionPlan | None = None
    stopped_reason: str | None = None
    dry_run: bool = False
    nb_skipped: int = 0  # documents déjà entièrement évalués par cette méthode, non rejoués


@dataclass(frozen=True)
class SplitReport:
    """Effectifs par jeu et par étiquette après un découpage ; `unlabeled` = laissés de côté."""

    counts: Mapping[Split, Mapping[LabelDataset, int]]
    unlabeled: int


@dataclass(frozen=True)
class FewshotExample:
    """Exemple synthétique de la bibliothèque `prompts/fewshot_examples.yaml`."""

    clause_text: str
    toxicity_type: ToxicityType
    level: int
    justification: str
    clause_type: str | None = None
