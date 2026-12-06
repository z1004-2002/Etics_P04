"""Export CSV et figure de comparaison de l'évaluation (M15)."""

import csv
import logging
from collections.abc import Mapping, Sequence
from pathlib import Path

from etics.application.evaluation_export import BASELINE_METHOD_NAME
from etics.domain.value_objects import Split

logger = logging.getLogger(__name__)

_METHODS_FILE = "methodes.csv"
_FALSE_NEGATIVES_FILE = "faux_negatifs.csv"
_FLAGGED_FILE = "signalees_non_toxique.csv"
_FIGURE_FILE = "comparaison_f1.png"


class CsvEvaluationExport:
    """CSV (séparateur `;`) ; la figure est ignorée (avec un avertissement) sans matplotlib."""

    def write(
        self,
        split: Split,
        methods: Sequence[Mapping[str, str]],
        false_negatives: Sequence[Mapping[str, str]],
        flagged_in_non_toxic: Sequence[Mapping[str, str]],
        directory: Path,
    ) -> tuple[Path, ...]:
        folder = directory / split.value
        folder.mkdir(parents=True, exist_ok=True)
        paths = [
            _write_csv(folder / _METHODS_FILE, methods),
            _write_csv(folder / _FALSE_NEGATIVES_FILE, false_negatives),
            _write_csv(folder / _FLAGGED_FILE, flagged_in_non_toxic),
        ]
        figure = _write_comparison_figure(split, methods, folder / _FIGURE_FILE)
        if figure is not None:
            paths.append(figure)
        return tuple(paths)


def _write_csv(path: Path, rows: Sequence[Mapping[str, str]]) -> Path:
    """Colonnes = union des clés des lignes (ordre d'apparition) : robuste à des lignes inégales."""
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        if not rows:
            return path
        fieldnames = list(dict.fromkeys(key for row in rows for key in row))
        writer = csv.DictWriter(handle, fieldnames=fieldnames, delimiter=";")
        writer.writeheader()
        writer.writerows(rows)
    return path


def _write_comparison_figure(
    split: Split, methods: Sequence[Mapping[str, str]], path: Path
) -> Path | None:
    try:
        import matplotlib  # noqa: PLC0415 (extra optionnelle `eval`)

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt  # noqa: PLC0415
    except ImportError:
        logger.warning("matplotlib absent : figure de comparaison non générée (extra `eval`).")
        return None
    scored = [row for row in methods if row.get("f1")]
    if not scored:
        return None
    names = [row["methode"] for row in scored]
    f1 = [float(row["f1"]) for row in scored]
    lower = [_ci_bound(row["f1_ic95"], 0, default=v) for row, v in zip(scored, f1, strict=True)]
    upper = [_ci_bound(row["f1_ic95"], 1, default=v) for row, v in zip(scored, f1, strict=True)]
    errors = [
        [max(0.0, v - lo) for v, lo in zip(f1, lower, strict=True)],
        [max(0.0, hi - v) for v, hi in zip(f1, upper, strict=True)],
    ]
    fig, ax = plt.subplots(figsize=(max(4, len(names) * 1.5), 4))
    ax.bar(names, f1, yerr=errors, capsize=4)
    baseline = _baseline_accuracy(methods)
    if baseline is not None:
        ax.axhline(baseline, color="red", linestyle="--", label="témoin trivial M13 (exactitude)")
        ax.legend()
    ax.set_ylabel("F1 (intervalle de confiance 95 %)")
    ax.set_title(f"Comparaison des méthodes — split {split.value}")
    ax.set_ylim(0, 1)
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def _baseline_accuracy(methods: Sequence[Mapping[str, str]]) -> float | None:
    for row in methods:
        if row.get("methode") == BASELINE_METHOD_NAME and row.get("exactitude"):
            return float(row["exactitude"])
    return None


def _ci_bound(formatted: str, index: int, *, default: float) -> float:
    if not formatted:
        return default
    bounds = formatted.strip("[]").split(";")
    return float(bounds[index])
