"""Évaluation des méthodes au niveau document, avec garde-fous contre les fuites."""

import logging
from collections import defaultdict
from collections.abc import Callable, Sequence

from etics.application.errors import EvaluationRefusedError
from etics.application.evaluation import (
    UNKNOWN,
    EvaluationReport,
    GroupMetrics,
    MethodEvaluation,
    MethodKey,
    ScoredDocument,
    SplitMembership,
)
from etics.application.ports.evaluation_repository import EvaluationRepository
from etics.domain.services.metrics import (
    ConfusionMatrix,
    average_precision,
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

    def __init__(self, *, repository: EvaluationRepository, min_precision: float) -> None:
        self._repository = repository
        self._min_precision = min_precision

    def execute(self, split: Split, *, confirm_test: bool = False) -> EvaluationReport:
        if split is Split.TEST and not confirm_test:
            raise EvaluationRefusedError(
                "Le split `test` ne se mesure qu'une fois, sur confirmation explicite."
            )
        memberships = self._repository.memberships()
        check_split_integrity(memberships)
        in_split = sum(1 for m in memberships if m.split is split)
        thresholds = self._dev_thresholds()
        by_method = _group_by_method(self._repository.scores(split))
        methods = tuple(
            self._evaluate(method, docs, thresholds.get(method), in_split)
            for method, docs in sorted(by_method.items())
        )
        return EvaluationReport(
            split=split,
            min_precision=self._min_precision,
            methods=methods,
            clause_stats=tuple(self._repository.clause_flag_stats(split)),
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

    @staticmethod
    def _evaluate(
        method: MethodKey, docs: Sequence[ScoredDocument], threshold: int | None, in_split: int
    ) -> MethodEvaluation:
        labels = [d.label_dataset is LabelDataset.TOXIC for d in docs]
        scores = [d.score for d in docs]
        if threshold is None:
            logger.warning("Méthode %s : aucun seuil satisfaisant sur dev.", method)
        return MethodEvaluation(
            method=method,
            nb_scored=len(docs),
            nb_in_split=in_split,
            threshold=threshold,
            confusion=_confusion(docs, threshold),
            roc_auc=roc_auc(scores, labels),
            pr_auc=average_precision(scores, labels),
            by_origin=_breakdown(docs, threshold, lambda d: d.origin),
            by_contract_type=_breakdown(docs, threshold, lambda d: d.contract_type),
        )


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
        result.append(GroupMetrics(name, confusion))
    return tuple(result)
