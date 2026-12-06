"""Mise en forme de l'évaluation pour l'export (CSV, figures) : aucune E/S ici."""

from etics.application.dataset import ShortcutScore
from etics.application.evaluation import EvaluationReport
from etics.domain.services.metrics import ConfidenceInterval

Row = dict[str, str]

BASELINE_METHOD_NAME = "temoin_trivial_m13"

_COLUMNS = (
    "methode",
    "nb_documents_evalues",
    "nb_documents_dans_le_split",
    "nb_appels_llm",
    "seuil",
    "exactitude",
    "precision",
    "precision_ic95",
    "rappel",
    "rappel_ic95",
    "f1",
    "f1_ic95",
    "roc_auc",
    "roc_auc_ic95",
    "pr_auc",
    "pr_auc_ic95",
)


def _fmt(value: float | None) -> str:
    return "" if value is None else f"{value:.4f}"


def _fmt_ci(ci: ConfidenceInterval | None) -> str:
    return "" if ci is None else f"[{ci.lower:.4f}; {ci.upper:.4f}]"


def method_rows(report: EvaluationReport) -> list[Row]:
    return [
        {
            "methode": str(m.method),
            "nb_documents_evalues": str(m.nb_scored),
            "nb_documents_dans_le_split": str(m.nb_in_split),
            "nb_appels_llm": str(m.nb_calls),
            "seuil": "" if m.threshold is None else str(m.threshold),
            "exactitude": _fmt(m.confusion.accuracy if m.confusion else None),
            "precision": _fmt(m.confusion.precision if m.confusion else None),
            "precision_ic95": _fmt_ci(m.precision_ci),
            "rappel": _fmt(m.confusion.recall if m.confusion else None),
            "rappel_ic95": _fmt_ci(m.recall_ci),
            "f1": _fmt(m.confusion.f1 if m.confusion else None),
            "f1_ic95": _fmt_ci(m.f1_ci),
            "roc_auc": _fmt(m.roc_auc),
            "roc_auc_ic95": _fmt_ci(m.roc_auc_ci),
            "pr_auc": _fmt(m.pr_auc),
            "pr_auc_ic95": _fmt_ci(m.pr_auc_ci),
        }
        for m in report.methods
    ]


def baseline_row(baseline: ShortcutScore | None) -> Row | None:
    """Ligne du témoin trivial (M13) : seule `exactitude` est comparable aux méthodes."""
    if baseline is None or baseline.accuracy is None:
        return None
    row: Row = dict.fromkeys(_COLUMNS, "")
    row["methode"] = BASELINE_METHOD_NAME
    row["nb_appels_llm"] = "0"
    row["exactitude"] = _fmt(baseline.accuracy)
    return row


def false_negative_rows(report: EvaluationReport) -> list[Row]:
    """Documents `toxique` sans aucune clause signalée : à relire, pas une mesure de justesse."""
    return [
        {"methode": str(m.method), "document_id": str(document_id)}
        for m in report.methods
        for document_id in m.false_negatives
    ]


def flagged_in_non_toxic_rows(report: EvaluationReport) -> list[Row]:
    """Documents `non_toxique` avec au moins une clause signalée : à relire."""
    return [
        {"methode": str(m.method), "document_id": str(document_id)}
        for m in report.methods
        for document_id in m.flagged_in_non_toxic
    ]
