from decimal import Decimal
from pathlib import Path

from etics.application.dto import IngestItem, IngestReport, IngestStatus, QualityReport
from etics.application.quality_summary import summarize_quality


def item(name: str, status: IngestStatus, **kwargs: object) -> IngestItem:
    return IngestItem(Path(name), None, status, **kwargs)  # type: ignore[arg-type]


def quality(missing: tuple[str, ...], pct: str) -> QualityReport:
    return QualityReport((), Decimal(pct), ("a", "b"), missing)


def test_fill_rate_and_mean_completeness_cover_every_extracted_document() -> None:
    report = IngestReport(
        (
            item("x.pdf", IngestStatus.ACCEPTED, quality=quality((), "100")),
            item("y.pdf", IngestStatus.ACCEPTED, quality=quality(("b",), "50")),
        )
    )

    summary = summarize_quality(report)

    assert summary.mean_completeness_pct == Decimal("75.0")
    assert [(f.field, f.filled, f.total) for f in summary.field_fills] == [("a", 2, 2), ("b", 1, 2)]


def test_rejections_are_grouped_by_reason() -> None:
    report = IngestReport(
        (
            item("x.pdf", IngestStatus.REJECTED, reason="citation introuvable"),
            item("y.pdf", IngestStatus.REJECTED, reason="citation introuvable"),
        )
    )

    summary = summarize_quality(report)

    assert summary.rejection_reasons == (("citation introuvable", 2),)
    assert summary.unexplained == ()


def test_rejection_without_reason_is_reported_as_unexplained() -> None:
    report = IngestReport((item("x.pdf", IngestStatus.REJECTED),))

    assert summarize_quality(report).unexplained == (Path("x.pdf"),)


def test_summary_of_documents_without_quality_has_no_mean() -> None:
    report = IngestReport((item("x.pdf", IngestStatus.DUPLICATE),))

    summary = summarize_quality(report)

    assert summary.mean_completeness_pct is None
    assert summary.nb_documents == 0
