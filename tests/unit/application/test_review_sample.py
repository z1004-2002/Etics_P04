from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

import pytest

from etics.application.errors import NotFoundError
from etics.application.read_models import (
    ClauseView,
    ClauseWithAssessments,
    DocumentDetail,
)
from etics.application.review_sample import FlaggedClause, ReviewDecision
from etics.application.use_cases.review_clause import ReviewClause
from etics.application.use_cases.review_sample import ExportReviewSample, ImportReview
from tests.fakes.fakes import FixedClock, InMemoryApiQueries, InMemoryToxicityRepository


class MemorySheet:
    def __init__(self, decisions: Sequence[ReviewDecision] = ()) -> None:
        self.written: list[FlaggedClause] = []
        self._decisions = list(decisions)

    def write(self, clauses: Sequence[FlaggedClause], path: Path, *, overwrite: bool) -> None:
        self.written = list(clauses)

    def read(self, path: Path) -> list[ReviewDecision]:
        return self._decisions


class Flagged:
    def __init__(self, count: int) -> None:
        self._count = count

    def flagged_clauses(self) -> list[FlaggedClause]:
        return [FlaggedClause(i, 1, f"texte {i}", "regles", "toxique_juridiquement", 80, "")
                for i in range(1, self._count + 1)]  # fmt: skip


def test_export_draws_n_flagged_clauses_reproducibly() -> None:
    first, second = MemorySheet(), MemorySheet()

    ExportReviewSample(queries=Flagged(30), sheet=first).execute(
        Path("r.csv"), n=5, seed=3, overwrite=False
    )
    ExportReviewSample(queries=Flagged(30), sheet=second).execute(
        Path("r.csv"), n=5, seed=3, overwrite=False
    )

    assert len(first.written) == 5
    assert first.written == second.written


def test_export_without_flagged_clause_is_an_error() -> None:
    with pytest.raises(NotFoundError):
        ExportReviewSample(queries=Flagged(0), sheet=MemorySheet()).execute(
            Path("r.csv"), n=5, seed=3, overwrite=False
        )


def importer(decisions: list[ReviewDecision]) -> tuple[InMemoryToxicityRepository, ImportReview]:
    toxicity = InMemoryToxicityRepository()
    detail = DocumentDetail(1, "a.pdf", None, None, None, None, "pdf", 1, None)
    clause = ClauseWithAssessments(ClauseView(7, 1, "texte"), ())
    queries = InMemoryApiQueries(details=[detail], clauses={1: [clause]})
    review = ReviewClause(
        queries=queries, toxicity=toxicity, clock=FixedClock(datetime(2026, 1, 1))
    )
    return toxicity, ImportReview(sheet=MemorySheet(decisions), review=review)


def test_import_writes_gold_annotations_and_skips_unreviewed_lines() -> None:
    decisions = [
        ReviewDecision(2, "7", "toxique_moralement", "60", "flou", "Camille"),
        ReviewDecision(3, "7", "", "", "", ""),
    ]
    toxicity, use_case = importer(decisions)

    report = use_case.execute(Path("r.csv"))

    assert (report.imported, report.skipped, report.errors) == (1, 1, ())
    saved = toxicity.saved[0]
    assert saved.is_gold and saved.annotator == "Camille" and saved.level.value == 60


def test_import_reports_invalid_lines_without_stopping() -> None:
    decisions = [
        ReviewDecision(2, "7", "inventé", "60", "", ""),
        ReviewDecision(3, "999", "saine", "0", "", ""),
        ReviewDecision(4, "7", "saine", "150", "", ""),
        ReviewDecision(5, "7", "saine", "10", "", ""),
    ]
    toxicity, use_case = importer(decisions)

    report = use_case.execute(Path("r.csv"), annotator="Relecteur")

    assert report.imported == 1
    assert len(report.errors) == 3
    assert toxicity.saved[0].annotator == "Relecteur"
