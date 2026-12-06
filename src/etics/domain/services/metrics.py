"""Métriques de classification au niveau document (aucune mesure au niveau clause)."""

import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class ConfusionMatrix:
    """Classe positive = document `toxique` ; chaque ratio vaut `None` s'il n'est pas défini."""

    tp: int
    fp: int
    fn: int
    tn: int

    @classmethod
    def from_predictions(
        cls, labels: Sequence[bool], predictions: Sequence[bool]
    ) -> "ConfusionMatrix":
        pairs = list(zip(labels, predictions, strict=True))
        return cls(
            tp=sum(1 for y, p in pairs if y and p),
            fp=sum(1 for y, p in pairs if not y and p),
            fn=sum(1 for y, p in pairs if y and not p),
            tn=sum(1 for y, p in pairs if not y and not p),
        )

    @property
    def precision(self) -> float | None:
        return _ratio(self.tp, self.tp + self.fp)

    @property
    def recall(self) -> float | None:
        return _ratio(self.tp, self.tp + self.fn)

    @property
    def f1(self) -> float | None:
        precision, recall = self.precision, self.recall
        if precision is None or recall is None or precision + recall == 0:
            return None
        return 2 * precision * recall / (precision + recall)

    @property
    def accuracy(self) -> float | None:
        return _ratio(self.tp + self.tn, self.tp + self.fp + self.fn + self.tn)


def _ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def roc_auc(scores: Sequence[float], labels: Sequence[bool]) -> float | None:
    """Probabilité qu'un document toxique ait un score supérieur à un sain (égalité = 1/2)."""
    positives = [s for s, y in zip(scores, labels, strict=True) if y]
    negatives = [s for s, y in zip(scores, labels, strict=True) if not y]
    if not positives or not negatives:
        return None
    wins = sum((p > n) + 0.5 * (p == n) for p in positives for n in negatives)
    return wins / (len(positives) * len(negatives))


def average_precision(scores: Sequence[float], labels: Sequence[bool]) -> float | None:
    """PR-AUC par précision moyenne : somme des gains de rappel pondérés par la précision."""
    total_positives = sum(labels)
    if total_positives == 0 or total_positives == len(labels):
        return None
    result, previous_recall = 0.0, 0.0
    for threshold in sorted(set(scores), reverse=True):
        matrix = ConfusionMatrix.from_predictions(labels, [s >= threshold for s in scores])
        recall, precision = matrix.recall, matrix.precision
        assert recall is not None and precision is not None
        result += (recall - previous_recall) * precision
        previous_recall = recall
    return result


@dataclass(frozen=True)
class ConfidenceInterval:
    lower: float
    upper: float


def bootstrap_confidence_interval(
    metric: Callable[[Sequence[bool], Sequence[int]], float | None],
    labels: Sequence[bool],
    scores: Sequence[int],
    *,
    resamples: int,
    seed: int,
    confidence: float = 0.95,
) -> ConfidenceInterval | None:
    """Rééchantillonnage de documents (avec remise) ; `None` si le corpus est vide."""
    n = len(labels)
    if n == 0:
        return None
    rng = random.Random(seed)
    values: list[float] = []
    for _ in range(resamples):
        indices = [rng.randrange(n) for _ in range(n)]
        value = metric([labels[i] for i in indices], [scores[i] for i in indices])
        if value is not None:
            values.append(value)
    if not values:
        return None
    values.sort()
    alpha = (1 - confidence) / 2
    lower = values[max(0, int(alpha * len(values)))]
    upper = values[min(len(values) - 1, int((1 - alpha) * len(values)))]
    return ConfidenceInterval(lower, upper)


def choose_threshold(
    scores: Sequence[int], labels: Sequence[bool], min_precision: float
) -> int | None:
    """Seuil maximisant le rappel sous une précision minimale ; `None` si aucun ne convient."""
    best: tuple[float, float, int] | None = None
    for threshold in sorted(set(scores)):
        matrix = ConfusionMatrix.from_predictions(labels, [s >= threshold for s in scores])
        precision, recall = matrix.precision, matrix.recall
        if precision is None or recall is None or precision < min_precision:
            continue
        candidate = (recall, precision, threshold)
        if best is None or candidate > best:
            best = candidate
    return None if best is None else best[2]
