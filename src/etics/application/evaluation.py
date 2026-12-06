"""Objets de l'évaluation au niveau document et de l'entrepôt."""

from collections.abc import Mapping
from dataclasses import dataclass

from etics.domain.services.metrics import ConfidenceInterval, ConfusionMatrix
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
    roc_auc: float | None = None


@dataclass(frozen=True)
class MethodEvaluation:
    """Métriques d'une méthode ; sans seuil sur `dev`, seules les AUC sont calculées.

    Les intervalles de confiance viennent d'un rééchantillonnage de documents (corpus petit).
    `false_negatives` = documents `toxique` sans aucune clause signalée (score nul) ;
    `flagged_in_non_toxic` = documents `non_toxique` avec au moins une clause signalée :
    les deux sont des listes à relire à la main, pas une mesure de justesse supplémentaire.
    """

    method: MethodKey
    nb_scored: int
    nb_in_split: int
    nb_calls: int
    threshold: int | None
    confusion: ConfusionMatrix | None
    roc_auc: float | None
    pr_auc: float | None
    by_origin: tuple[GroupMetrics, ...] = ()
    by_contract_type: tuple[GroupMetrics, ...] = ()
    precision_ci: ConfidenceInterval | None = None
    recall_ci: ConfidenceInterval | None = None
    f1_ci: ConfidenceInterval | None = None
    roc_auc_ci: ConfidenceInterval | None = None
    pr_auc_ci: ConfidenceInterval | None = None
    false_negatives: tuple[int, ...] = ()
    flagged_in_non_toxic: tuple[int, ...] = ()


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
