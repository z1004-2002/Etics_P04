"""Évaluation des méthodes au niveau document, avec garde-fous contre les fuites."""

import logging
from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from etics.application.errors import EvaluationRefusedError
from etics.application.evaluation import (
    UNKNOWN,
    ClauseFlagStat,
    EvaluationReport,
    GroupMetrics,
    MethodEvaluation,
    MethodKey,
    ScoredDocument,
    SplitMembership,
)
from etics.application.ports.evaluation_repository import EvaluationRepository
from etics.domain.services.metrics import (
    ConfidenceInterval,
    ConfusionMatrix,
    average_precision,
    bootstrap_confidence_interval,
    choose_threshold,
    roc_auc,
)
from etics.domain.value_objects import LabelDataset, Split

logger = logging.getLogger(__name__)


def check_split_integrity(memberships: Sequence[SplitMembership]) -> None:
    """Refuse un document ou un groupe dans deux splits, ou une classe absente d'un split."""
    problems: list[str] = []
    splits_of_document: dict[int, set[Split]] = defaultdict(set)
    splits_of_group: dict[str, set[Split]] = defaultdict(set)
    classes: dict[Split, set[LabelDataset]] = defaultdict(set)
    for member in memberships:
        splits_of_document[member.document_id].add(member.split)
        if member.group_id:
            splits_of_group[member.group_id].add(member.split)
        classes[member.split].add(member.label_dataset)
    problems += [
        f"document {d} dans plusieurs splits" for d, s in splits_of_document.items() if len(s) > 1
    ]
    problems += [
        f"groupe {g} dans plusieurs splits" for g, s in splits_of_group.items() if len(s) > 1
    ]
    for split in Split:
        missing = set(LabelDataset) - classes[split]
        if missing:
            names = ", ".join(sorted(label.value for label in missing))
            problems.append(f"classe absente du split {split.value} : {names}")
    if problems:
        raise EvaluationRefusedError("Évaluation refusée : " + " ; ".join(problems))


class EvaluateMethods:
    """Seuil choisi sur `dev` (rappel maximal sous précision minimale), appliqué tel quel."""

    def __init__(
        self,
        *,
        repository: EvaluationRepository,
        min_precision: float,
        bootstrap_resamples: int = 1000,
        bootstrap_seed: int = 42,
    ) -> None:
        self._repository = repository
        self._min_precision = min_precision
        self._resamples = bootstrap_resamples
        self._seed = bootstrap_seed

    def execute(self, split: Split, *, confirm_test: bool = False) -> EvaluationReport:
        if split is Split.TEST and not confirm_test:
            raise EvaluationRefusedError(
                "Le split `test` ne se mesure qu'une fois, sur confirmation explicite."
            )
        memberships = self._repository.memberships()
        check_split_integrity(memberships)
        in_split = sum(1 for m in memberships if m.split is split)
        thresholds = self._dev_thresholds()
        clause_stats = tuple(self._repository.clause_flag_stats(split))
        calls = _calls_by_method(clause_stats)
        by_method = _group_by_method(self._repository.scores(split))
        methods = tuple(
            self._evaluate(method, docs, thresholds.get(method), in_split, calls.get(method, 0))
            for method, docs in sorted(by_method.items())
        )
        return EvaluationReport(
            split=split,
            min_precision=self._min_precision,
            methods=methods,
            clause_stats=clause_stats,
        )

    def _dev_thresholds(self) -> dict[MethodKey, int | None]:
        dev = _group_by_method(self._repository.scores(Split.DEV))
        return {
            method: choose_threshold(
                [d.score for d in docs],
                [d.label_dataset is LabelDataset.TOXIC for d in docs],
                self._min_precision,
            )
            for method, docs in dev.items()
        }

    def _evaluate(
        self,
        method: MethodKey,
        docs: Sequence[ScoredDocument],
        threshold: int | None,
        in_split: int,
        nb_calls: int,
    ) -> MethodEvaluation:
        labels = [d.label_dataset is LabelDataset.TOXIC for d in docs]
        scores = [d.score for d in docs]
        if threshold is None:
            logger.warning("Méthode %s : aucun seuil satisfaisant sur dev.", method)
        intervals = self._confidence_intervals(labels, scores, threshold)
        return MethodEvaluation(
            method=method,
            nb_scored=len(docs),
            nb_in_split=in_split,
            nb_calls=nb_calls,
            threshold=threshold,
            confusion=_confusion(docs, threshold),
            roc_auc=roc_auc(scores, labels),
            pr_auc=average_precision(scores, labels),
            by_origin=_breakdown(docs, threshold, lambda d: d.origin),
            by_contract_type=_breakdown(docs, threshold, lambda d: d.contract_type),
            precision_ci=intervals.precision,
            recall_ci=intervals.recall,
            f1_ci=intervals.f1,
            roc_auc_ci=intervals.roc_auc,
            pr_auc_ci=intervals.pr_auc,
            false_negatives=_false_negatives(docs),
            flagged_in_non_toxic=_flagged_in_non_toxic(docs),
        )

    def _confidence_intervals(
        self, labels: Sequence[bool], scores: Sequence[int], threshold: int | None
    ) -> "_Intervals":
        def interval(
            metric: Callable[[Sequence[bool], Sequence[int]], float | None],
        ) -> ConfidenceInterval | None:
            return bootstrap_confidence_interval(
                metric, labels, scores, resamples=self._resamples, seed=self._seed
            )

        precision = recall = f1 = None
        if threshold is not None:
            precision = interval(lambda y, s: _confusion_at(y, s, threshold).precision)
            recall = interval(lambda y, s: _confusion_at(y, s, threshold).recall)
            f1 = interval(lambda y, s: _confusion_at(y, s, threshold).f1)
        return _Intervals(
            precision=precision,
            recall=recall,
            f1=f1,
            roc_auc=interval(lambda y, s: roc_auc(s, y)),
            pr_auc=interval(lambda y, s: average_precision(s, y)),
        )


@dataclass(frozen=True)
class _Intervals:
    precision: ConfidenceInterval | None
    recall: ConfidenceInterval | None
    f1: ConfidenceInterval | None
    roc_auc: ConfidenceInterval | None
    pr_auc: ConfidenceInterval | None


def _confusion_at(labels: Sequence[bool], scores: Sequence[int], threshold: int) -> ConfusionMatrix:
    return ConfusionMatrix.from_predictions(labels, [s >= threshold for s in scores])


def _false_negatives(docs: Sequence[ScoredDocument]) -> tuple[int, ...]:
    return tuple(
        d.document_id for d in docs if d.label_dataset is LabelDataset.TOXIC and d.score == 0
    )


def _flagged_in_non_toxic(docs: Sequence[ScoredDocument]) -> tuple[int, ...]:
    return tuple(
        d.document_id for d in docs if d.label_dataset is LabelDataset.NON_TOXIC and d.score > 0
    )


def _calls_by_method(stats: Sequence[ClauseFlagStat]) -> dict[MethodKey, int]:
    """Une détection LLM fait un appel par clause ; `regles`/`embeddings_ml` n'ont aucun coût."""
    calls: dict[MethodKey, int] = defaultdict(int)
    for stat in stats:
        if stat.method.source.startswith("llm_"):
            calls[stat.method] += stat.nb_clauses
    return calls


def _group_by_method(scored: Sequence[ScoredDocument]) -> dict[MethodKey, list[ScoredDocument]]:
    grouped: dict[MethodKey, list[ScoredDocument]] = defaultdict(list)
    for item in scored:
        grouped[item.method].append(item)
    return grouped


def _confusion(docs: Sequence[ScoredDocument], threshold: int | None) -> ConfusionMatrix | None:
    if threshold is None:
        return None
    return ConfusionMatrix.from_predictions(
        [d.label_dataset is LabelDataset.TOXIC for d in docs], [d.score >= threshold for d in docs]
    )


def _breakdown(
    docs: Sequence[ScoredDocument],
    threshold: int | None,
    key: Callable[[ScoredDocument], str | None],
) -> tuple[GroupMetrics, ...]:
    if threshold is None:
        return ()
    groups: dict[str, list[ScoredDocument]] = defaultdict(list)
    for doc in docs:
        groups[key(doc) or UNKNOWN].append(doc)
    result = []
    for name, members in sorted(groups.items()):
        confusion = _confusion(members, threshold)
        assert confusion is not None
        labels = [d.label_dataset is LabelDataset.TOXIC for d in members]
        scores = [d.score for d in members]
        result.append(GroupMetrics(name, confusion, roc_auc(scores, labels)))
    return tuple(result)
