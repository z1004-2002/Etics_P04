"""Export d'un échantillon de clauses signalées et import des corrections humaines."""

import random
from pathlib import Path

from etics.application.errors import NotFoundError
from etics.application.ports.review_sheet import ReviewQueries, ReviewSheet
from etics.application.review_sample import ReviewDecision, ReviewImportReport
from etics.application.use_cases.review_clause import ReviewClause
from etics.domain.errors import EticsError
from etics.domain.value_objects import ToxicityType


class ExportReviewSample:
    """Tire `n` clauses signalées (graine fixée) : relecture ponctuelle, pas une vérité terrain."""

    def __init__(self, *, queries: ReviewQueries, sheet: ReviewSheet) -> None:
        self._queries = queries
        self._sheet = sheet

    def execute(self, path: Path, *, n: int, seed: int, overwrite: bool) -> int:
        flagged = sorted(self._queries.flagged_clauses(), key=lambda c: c.clause_id)
        if not flagged:
            raise NotFoundError("Aucune clause signalée à relire : lancer d'abord `etics detect`.")
        sample = random.Random(seed).sample(flagged, min(n, len(flagged)))
        self._sheet.write(sorted(sample, key=lambda c: c.clause_id), path, overwrite=overwrite)
        return len(sample)


class ImportReview:
    """Chaque ligne relue devient une nouvelle annotation (jamais d'écrasement)."""

    def __init__(self, *, sheet: ReviewSheet, review: ReviewClause) -> None:
        self._sheet = sheet
        self._review = review

    def execute(self, path: Path, *, annotator: str | None = None) -> ReviewImportReport:
        imported, skipped, errors = 0, 0, []
        for decision in self._sheet.read(path):
            if not decision.toxicity_type.strip() and not decision.level.strip():
                skipped += 1
                continue
            try:
                self._apply(decision, annotator)
            except (EticsError, ValueError) as error:
                errors.append(f"ligne {decision.line} : {error}")
            else:
                imported += 1
        return ReviewImportReport(imported, skipped, tuple(errors))

    def _apply(self, decision: ReviewDecision, annotator: str | None) -> None:
        self._review.execute(
            int(decision.clause_id),
            toxicity_type=ToxicityType(decision.toxicity_type.strip()),
            level=int(decision.level),
            comment=decision.comment,
            annotator=decision.annotator.strip() or annotator,
        )
