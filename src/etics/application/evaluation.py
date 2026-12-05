"""Objets de l'évaluation au niveau document et de l'entrepôt."""

from collections.abc import Mapping
from dataclasses import dataclass

from etics.domain.services.metrics import ConfusionMatrix
from etics.domain.value_objects import LabelDataset, Split

UNKNOWN = "inconnu"


@dataclass(frozen=True, order=True)
class MethodKey:
    """Une méthode = (source, modèle, version du prompt) ; `""` si non applicable."""

    source: str
    model: str
    prompt_version: str

    def __str__(self) -> str:
        return "/".join(part or "-" for part in (self.source, self.model, self.prompt_version))


@dataclass(frozen=True)
class ScoredDocument:
    """Score d'un document pour une méthode : niveau maximum de ses clauses (0-100)."""

    document_id: int
    label_dataset: LabelDataset
    method: MethodKey
    score: int
    origin: str | None = None
    contract_type: str | None = None


@dataclass(frozen=True)
class SplitMembership:
    document_id: int
    split: Split
    label_dataset: LabelDataset
    group_id: str | None = None


@dataclass(frozen=True)
class ClauseFlagStat:
    """Compte descriptif de clauses signalées ; jamais une mesure de justesse."""

    method: MethodKey
    label_dataset: LabelDataset
    clause_type: str | None
    nb_clauses: int
    nb_flagged: int


@dataclass(frozen=True)
class GroupMetrics:
    name: str
    confusion: ConfusionMatrix


@dataclass(frozen=True)
class MethodEvaluation:
    """Métriques d'une méthode ; sans seuil sur `dev`, seules les AUC sont calculées."""

    method: MethodKey
    nb_scored: int
    nb_in_split: int
    threshold: int | None
    confusion: ConfusionMatrix | None
    roc_auc: float | None
    pr_auc: float | None
    by_origin: tuple[GroupMetrics, ...] = ()
    by_contract_type: tuple[GroupMetrics, ...] = ()


@dataclass(frozen=True)
class EvaluationReport:
    split: Split
    min_precision: float
    methods: tuple[MethodEvaluation, ...]
    clause_stats: tuple[ClauseFlagStat, ...]


@dataclass(frozen=True)
class WarehouseReport:
    """Nombre de lignes par table de l'entrepôt après chargement."""

    counts: Mapping[str, int]
