"""Synthèse d'un rapport d'ingestion : complétude, remplissage par champ, rejets et motifs."""

from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from etics.application.dto import IngestReport, IngestStatus

_PERCENT_SCALE = Decimal("0.1")


@dataclass(frozen=True)
class FieldFill:
    field: str
    filled: int
    total: int


@dataclass(frozen=True)
class QualitySummary:
    """`unexplained` doit rester vide : tout rejet ou arrêt porte un motif."""

    nb_documents: int
    mean_completeness_pct: Decimal | None
    field_fills: tuple[FieldFill, ...]
    rejection_reasons: tuple[tuple[str, int], ...]
    unexplained: tuple[Path, ...]


def summarize_quality(report: IngestReport) -> QualitySummary:
    """Les champs sont comptés sur tous les documents extraits, y compris rejetés ensuite."""
    qualities = [item.quality for item in report.items if item.quality is not None]
    total: Counter[str] = Counter()
    missing: Counter[str] = Counter()
    for quality in qualities:
        total.update(quality.tracked_fields)
        missing.update(quality.missing_fields)
    completeness = [q.completeness_pct for q in qualities if q.completeness_pct is not None]
    mean = sum(completeness, Decimal(0)) / len(completeness) if completeness else None
    failed = [
        i for i in report.items if i.status in (IngestStatus.REJECTED, IngestStatus.NOT_PROCESSED)
    ]
    reasons = Counter(i.reason for i in failed if i.reason)
    return QualitySummary(
        nb_documents=len(qualities),
        mean_completeness_pct=mean.quantize(_PERCENT_SCALE) if mean is not None else None,
        field_fills=tuple(FieldFill(f, total[f] - missing[f], total[f]) for f in sorted(total)),
        rejection_reasons=tuple(reasons.most_common()),
        unexplained=tuple(i.path for i in failed if not i.reason),
    )
