"""Modèles de lecture des documents analysés (textes anonymisés, aucun type SQL)."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class DocumentRef:
    document_id: int
    filename: str
    clause_count: int


@dataclass(frozen=True)
class ClauseView:
    clause_id: int
    position: int
    text: str
    title: str | None = None
    clause_type: str | None = None


@dataclass(frozen=True)
class DocumentContext:
    """Ce que l'on sait d'un document analysé : champs du contrat et clauses."""

    document_id: int
    filename: str
    contract: Mapping[str, Any] | None
    clauses: tuple[ClauseView, ...]


@dataclass(frozen=True)
class DocumentFilter:
    """Filtres de la liste des documents ; `source` choisit la méthode du niveau affiché."""

    split: str | None = None
    contract_type: str | None = None
    origin: str | None = None
    source: str | None = None
    level_min: int | None = None
    level_max: int | None = None
    verdict_type: str | None = None
    disagreement_only: bool = False
    search: str | None = None
    sort: str | None = None
    order: str = "desc"


@dataclass(frozen=True)
class DocumentSummary:
    document_id: int
    filename: str
    contract_type: str | None
    split: str | None
    label_dataset: str | None
    origin: str | None
    max_level: int | None
    completeness_pct: float | None
    verdict_type: str | None = None
    nb_toxic_clauses: int = 0
    max_source: str | None = None
    """Méthode ayant produit le niveau max (`regles`, `embeddings_ml`, `llm_zero`, …)."""
    max_justification: str | None = None


@dataclass(frozen=True)
class DocumentStats:
    """Compteurs globaux affichés en en-tête de la liste des documents (non filtrés)."""

    total_documents: int
    unverified_clauses: int
    verdict_mismatch: int
    disagreement_clauses: int


@dataclass(frozen=True)
class DocumentDetail:
    """Document et champs structurés du contrat (avec citations dans `contract["details"]`)."""

    document_id: int
    filename: str
    contract_type: str | None
    origin: str | None
    split: str | None
    label_dataset: str | None
    file_format: str
    nb_pages: int | None
    contract: Mapping[str, Any] | None


@dataclass(frozen=True)
class AssessmentView:
    """Résultat d'une méthode (ou correction humaine) sur une clause, avec sa traçabilité."""

    source: str
    model: str
    prompt_version: str
    toxicity_type: str
    level: int
    justification: str
    cited_sources: tuple[str, ...]
    is_gold: bool
    annotator: str | None


@dataclass(frozen=True)
class ClauseWithAssessments:
    clause: ClauseView
    assessments: tuple[AssessmentView, ...]


@dataclass(frozen=True)
class MethodVerdictRow:
    """Agrégat d'une méthode sur un document, avant application de la politique de verdict."""

    source: str
    model: str
    prompt_version: str
    max_level: int
    mean_level: float
    nb_flagged: int
    nb_clauses: int


@dataclass(frozen=True)
class MethodVerdict:
    row: MethodVerdictRow
    is_toxic: bool


@dataclass(frozen=True)
class DisagreementRow:
    """Clause où les méthodes (hors correction humaine) divergent ; à relire en priorité."""

    clause_id: int
    document_id: int
    filename: str
    clause_title: str | None
    clause_text: str
    levels: Mapping[str, int]
    gap: int
    nb_types: int
    verified: bool


@dataclass(frozen=True)
class HealthReport:
    status: str
    database: str
    llm_backend: str
    llm_model: str
    llm_max_calls_per_run: int
    llm_token_budget: int
