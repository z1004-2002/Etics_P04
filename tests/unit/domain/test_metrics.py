from collections.abc import Sequence

import pytest

from etics.domain.services.metrics import (
    ConfusionMatrix,
    average_precision,
    bootstrap_confidence_interval,
    choose_threshold,
    roc_auc,
)


def test_confusion_metrics_match_a_hand_computed_case() -> None:
    # 5 documents toxiques : 3 trouvés, 2 manqués ; 5 sains : 1 signalé à tort.
    labels = [True] * 5 + [False] * 5
    predictions = [True, True, True, False, False, True, False, False, False, False]

    matrix = ConfusionMatrix.from_predictions(labels, predictions)

    assert (matrix.tp, matrix.fp, matrix.fn, matrix.tn) == (3, 1, 2, 4)
    assert matrix.precision == pytest.approx(0.75)
    assert matrix.recall == pytest.approx(0.6)
    assert matrix.f1 == pytest.approx(2 * 0.75 * 0.6 / 1.35)
    assert matrix.accuracy == pytest.approx(0.7)


def test_undefined_ratios_are_none() -> None:
    matrix = ConfusionMatrix(tp=0, fp=0, fn=0, tn=3)

    assert (matrix.precision, matrix.recall, matrix.f1) == (None, None, None)
    assert matrix.accuracy == 1.0


def test_roc_auc_on_a_four_document_case() -> None:
    # paires (toxique, sain) : 0.9>0.8, 0.9>0.6, 0.7<0.8, 0.7>0.6 -> 3/4
    assert roc_auc([0.9, 0.8, 0.7, 0.6], [True, False, True, False]) == pytest.approx(0.75)


def test_roc_auc_counts_ties_as_half() -> None:
    assert roc_auc([5, 5], [True, False]) == pytest.approx(0.5)


def test_pr_auc_on_a_four_document_case() -> None:
    # rappel 0.5 à précision 1, puis rappel 1 à précision 2/3 -> 0.5*1 + 0.5*(2/3)
    scores = [0.9, 0.8, 0.7, 0.6]

    assert average_precision(scores, [True, False, True, False]) == pytest.approx(5 / 6)


@pytest.mark.parametrize("labels", [[True, True], [False, False]])
def test_auc_need_both_classes(labels: list[bool]) -> None:
    assert roc_auc([1, 2], labels) is None
    assert average_precision([1, 2], labels) is None


def test_threshold_maximises_recall_under_the_minimum_precision() -> None:
    scores = [90, 80, 60, 50, 40, 10]
    labels = [True, True, False, True, False, False]

    # seuil 50 : précision 3/4 et rappel 1 ; seuil 40 : précision 3/5 < 0.7.
    assert choose_threshold(scores, labels, min_precision=0.7) == 50


def test_threshold_prefers_the_higher_precision_when_recall_ties() -> None:
    assert choose_threshold([90, 80, 70], [True, True, False], min_precision=0.5) == 80


def test_no_threshold_when_the_minimum_precision_is_unreachable() -> None:
    assert choose_threshold([90, 80], [False, True], min_precision=0.9) is None


def _accuracy(labels: Sequence[bool], scores: Sequence[int]) -> float | None:
    return ConfusionMatrix.from_predictions(labels, [s >= 50 for s in scores]).accuracy


def test_bootstrap_interval_brackets_the_point_estimate() -> None:
    labels = [True, True, False, False, False]
    scores = [90, 60, 40, 30, 10]

    interval = bootstrap_confidence_interval(_accuracy, labels, scores, resamples=200, seed=1)

    assert interval is not None
    assert interval.lower <= 1.0 <= interval.upper


def test_bootstrap_interval_is_reproducible_with_the_same_seed() -> None:
    labels = [True, True, False, False, False]
    scores = [90, 60, 40, 30, 10]

    first = bootstrap_confidence_interval(_accuracy, labels, scores, resamples=200, seed=7)
    second = bootstrap_confidence_interval(_accuracy, labels, scores, resamples=200, seed=7)

    assert first == second


def test_bootstrap_interval_on_empty_corpus_is_none() -> None:
    assert bootstrap_confidence_interval(_accuracy, [], [], resamples=50, seed=1) is None
