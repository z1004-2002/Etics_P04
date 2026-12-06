from etics.application.dataset import ShortcutScore
from etics.application.evaluation import (
    EvaluationReport,
    MethodEvaluation,
    MethodKey,
)
from etics.application.evaluation_export import (
    baseline_row,
    false_negative_rows,
    flagged_in_non_toxic_rows,
    method_rows,
)
from etics.domain.services.metrics import ConfidenceInterval, ConfusionMatrix
from etics.domain.value_objects import Split

METHOD = MethodKey("regles", "", "")


def evaluation(**overrides: object) -> MethodEvaluation:
    base: dict[str, object] = {
        "method": METHOD,
        "nb_scored": 4,
        "nb_in_split": 4,
        "nb_calls": 0,
        "threshold": 50,
        "confusion": ConfusionMatrix(tp=2, fp=0, fn=0, tn=2),
        "roc_auc": 1.0,
        "pr_auc": 1.0,
    }
    base.update(overrides)
    return MethodEvaluation(**base)  # type: ignore[arg-type]


def report(*methods: MethodEvaluation) -> EvaluationReport:
    return EvaluationReport(split=Split.DEV, min_precision=0.7, methods=methods, clause_stats=())


def test_method_row_has_the_expected_columns_and_values() -> None:
    item = evaluation(precision_ci=ConfidenceInterval(0.6, 1.0))

    rows = method_rows(report(item))

    assert rows[0]["methode"] == str(METHOD)
    assert rows[0]["exactitude"] == "1.0000"
    assert rows[0]["precision_ic95"] == "[0.6000; 1.0000]"


def test_method_row_without_threshold_leaves_confusion_fields_empty() -> None:
    item = evaluation(threshold=None, confusion=None)

    rows = method_rows(report(item))

    assert (rows[0]["precision"], rows[0]["seuil"]) == ("", "")


def test_baseline_row_carries_only_accuracy() -> None:
    row = baseline_row(ShortcutScore(accuracy=0.8, folds=5, features=("length",)))

    assert row is not None
    assert row["methode"] == "temoin_trivial_m13"
    assert row["exactitude"] == "0.8000"
    assert row["precision"] == ""


def test_baseline_row_is_none_without_a_score() -> None:
    assert baseline_row(None) is None
    assert baseline_row(ShortcutScore(accuracy=None, folds=5, features=())) is None


def test_false_negative_rows_list_method_and_document() -> None:
    item = evaluation(false_negatives=(5, 7))

    rows = false_negative_rows(report(item))

    assert rows == [
        {"methode": str(METHOD), "document_id": "5"},
        {"methode": str(METHOD), "document_id": "7"},
    ]


def test_flagged_in_non_toxic_rows_list_method_and_document() -> None:
    item = evaluation(flagged_in_non_toxic=(9,))

    assert flagged_in_non_toxic_rows(report(item)) == [{"methode": str(METHOD), "document_id": "9"}]
