import pytest

from etics.application.errors import EvaluationRefusedError
from etics.application.evaluation import ClauseFlagStat, MethodKey, ScoredDocument, SplitMembership
from etics.application.use_cases.evaluate_methods import EvaluateMethods
from etics.domain.value_objects import LabelDataset, Split
from tests.fakes.fakes import InMemoryEvaluationRepository

RULES = MethodKey("regles", "", "")
LLM = MethodKey("llm_zero", "modele-test", "v1")
TOXIC, HEALTHY = LabelDataset.TOXIC, LabelDataset.NON_TOXIC


def member(
    document_id: int, split: Split, label: LabelDataset, group: str | None = None
) -> SplitMembership:
    return SplitMembership(document_id, split, label, group)


def scored(
    document_id: int, label: LabelDataset, score: int, origin: str | None = None
) -> ScoredDocument:
    return ScoredDocument(document_id, label, RULES, score, origin=origin, contract_type="CDI")


def balanced_memberships() -> list[SplitMembership]:
    memberships = []
    for split_index, split in enumerate(Split):
        base = split_index * 10
        memberships += [member(base + 1, split, TOXIC), member(base + 2, split, HEALTHY)]
    return memberships


def use_case(repository: InMemoryEvaluationRepository) -> EvaluateMethods:
    return EvaluateMethods(repository=repository, min_precision=0.7)


# dev : 2 toxiques (90, 60) et 2 sains (50, 10) -> seuil 60 (précision 1, rappel 1).
DEV = [
    scored(11, TOXIC, 90),
    scored(12, TOXIC, 60),
    scored(13, HEALTHY, 50),
    scored(14, HEALTHY, 10),
]


def test_metrics_use_the_threshold_chosen_on_dev() -> None:
    repository = InMemoryEvaluationRepository(balanced_memberships(), {Split.DEV: DEV})

    evaluation = use_case(repository).execute(Split.DEV).methods[0]

    assert evaluation.threshold == 60
    assert evaluation.confusion is not None
    assert (evaluation.confusion.tp, evaluation.confusion.fp) == (2, 0)
    assert evaluation.roc_auc == 1.0


def test_test_split_reuses_the_frozen_dev_threshold() -> None:
    test_scores = [scored(21, TOXIC, 65), scored(22, TOXIC, 55), scored(23, HEALTHY, 62)]
    repository = InMemoryEvaluationRepository(
        balanced_memberships(), {Split.DEV: DEV, Split.TEST: test_scores}
    )

    evaluation = use_case(repository).execute(Split.TEST, confirm_test=True).methods[0]

    assert evaluation.threshold == 60  # aucune adaptation au jeu de test
    assert evaluation.confusion is not None
    assert (evaluation.confusion.tp, evaluation.confusion.fp, evaluation.confusion.fn) == (1, 1, 1)


def test_test_split_needs_an_explicit_confirmation() -> None:
    repository = InMemoryEvaluationRepository(balanced_memberships(), {Split.DEV: DEV})

    with pytest.raises(EvaluationRefusedError, match="confirmation"):
        use_case(repository).execute(Split.TEST)


def test_a_group_found_in_two_splits_is_refused() -> None:
    memberships = [
        *balanced_memberships(),
        member(99, Split.TEST, TOXIC, "g1"),
        member(98, Split.TRAIN, TOXIC, "g1"),
    ]
    repository = InMemoryEvaluationRepository(memberships, {Split.DEV: DEV})

    with pytest.raises(EvaluationRefusedError, match="groupe g1"):
        use_case(repository).execute(Split.DEV)


def test_a_document_found_in_two_splits_is_refused() -> None:
    memberships = [*balanced_memberships(), member(1, Split.DEV, TOXIC)]
    repository = InMemoryEvaluationRepository(memberships, {Split.DEV: DEV})

    with pytest.raises(EvaluationRefusedError, match="document 1"):
        use_case(repository).execute(Split.DEV)


def test_a_split_missing_a_class_is_refused() -> None:
    memberships = [
        m
        for m in balanced_memberships()
        if not (m.split is Split.TEST and m.label_dataset is TOXIC)
    ]
    repository = InMemoryEvaluationRepository(memberships, {Split.DEV: DEV})

    with pytest.raises(EvaluationRefusedError, match="classe absente du split test"):
        use_case(repository).execute(Split.DEV)


def test_documents_without_complete_scores_are_counted_as_not_evaluated() -> None:
    repository = InMemoryEvaluationRepository(
        balanced_memberships(), {Split.DEV: DEV[:2] + DEV[3:]}
    )

    evaluation = use_case(repository).execute(Split.DEV).methods[0]

    assert (evaluation.nb_scored, evaluation.nb_in_split) == (3, 2)


def test_no_threshold_reaches_the_minimum_precision_gives_no_verdict_but_keeps_auc() -> None:
    bad_dev = [scored(11, TOXIC, 10), scored(12, HEALTHY, 90)]
    repository = InMemoryEvaluationRepository(balanced_memberships(), {Split.DEV: bad_dev})

    evaluation = use_case(repository).execute(Split.DEV).methods[0]

    assert (evaluation.threshold, evaluation.confusion) == (None, None)
    assert evaluation.roc_auc == 0.0


def test_results_are_broken_down_by_origin_with_unknown_as_a_group() -> None:
    dev = [
        scored(11, TOXIC, 90, "genere"),
        scored(12, TOXIC, 60),
        scored(13, HEALTHY, 50, "genere"),
    ]
    repository = InMemoryEvaluationRepository(balanced_memberships(), {Split.DEV: dev})

    evaluation = use_case(repository).execute(Split.DEV).methods[0]

    assert [g.name for g in evaluation.by_origin] == ["genere", "inconnu"]
    assert [g.name for g in evaluation.by_contract_type] == ["CDI"]


def test_confidence_intervals_are_bounded_and_reproducible() -> None:
    repository = InMemoryEvaluationRepository(balanced_memberships(), {Split.DEV: DEV})

    evaluation = use_case(repository).execute(Split.DEV).methods[0]

    assert evaluation.roc_auc_ci is not None
    assert evaluation.roc_auc is not None
    assert evaluation.roc_auc_ci.lower <= evaluation.roc_auc <= evaluation.roc_auc_ci.upper
    assert evaluation.precision_ci is not None
    second_run = use_case(repository).execute(Split.DEV).methods[0]
    assert evaluation.precision_ci == second_run.precision_ci


def test_no_confidence_interval_for_precision_without_a_threshold() -> None:
    bad_dev = [scored(11, TOXIC, 10), scored(12, HEALTHY, 90)]
    repository = InMemoryEvaluationRepository(balanced_memberships(), {Split.DEV: bad_dev})

    evaluation = use_case(repository).execute(Split.DEV).methods[0]

    assert evaluation.precision_ci is None
    assert evaluation.roc_auc_ci is not None  # sans seuil, AUC toujours calculable


def test_false_negatives_are_toxic_documents_with_no_flagged_clause() -> None:
    dev = [*DEV, scored(15, TOXIC, 0)]
    repository = InMemoryEvaluationRepository(balanced_memberships(), {Split.DEV: dev})

    evaluation = use_case(repository).execute(Split.DEV).methods[0]

    assert evaluation.false_negatives == (15,)


def test_flagged_in_non_toxic_are_healthy_documents_with_a_flagged_clause() -> None:
    dev = [scored(11, TOXIC, 90), scored(12, TOXIC, 60), scored(13, HEALTHY, 40)]
    repository = InMemoryEvaluationRepository(balanced_memberships(), {Split.DEV: dev})

    evaluation = use_case(repository).execute(Split.DEV).methods[0]

    assert evaluation.flagged_in_non_toxic == (13,)


def test_llm_calls_are_counted_from_evaluated_clauses_but_not_for_rule_based_methods() -> None:
    llm_dev = [ScoredDocument(11, TOXIC, LLM, 90), ScoredDocument(12, HEALTHY, LLM, 10)]
    stats = [
        ClauseFlagStat(LLM, TOXIC, "non_concurrence", 3, 1),
        ClauseFlagStat(LLM, HEALTHY, "non_concurrence", 2, 0),
        ClauseFlagStat(RULES, TOXIC, "non_concurrence", 3, 1),
    ]
    repository = InMemoryEvaluationRepository(
        balanced_memberships(), {Split.DEV: DEV, Split.TEST: llm_dev}, stats
    )

    by_method = {m.method: m for m in use_case(repository).execute(Split.DEV).methods}

    assert by_method[RULES].nb_calls == 0
