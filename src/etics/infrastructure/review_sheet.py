"""Feuille de relecture en CSV (séparateur `;`, UTF-8 avec BOM pour ouverture dans Excel)."""

import csv
from collections.abc import Sequence
from pathlib import Path

from etics.application.errors import VerificationSheetError
from etics.application.review_sample import FlaggedClause, ReviewDecision

_EXPORTED = (
    "clause_id", "document_id", "text", "detected_source", "detected_type", "detected_level",
    "justification",
)  # fmt: skip
_REVIEWED = ("review_type", "review_level", "review_comment", "annotator")


class CsvReviewSheet:
    def write(self, clauses: Sequence[FlaggedClause], path: Path, *, overwrite: bool) -> None:
        if path.exists() and not overwrite:
            raise VerificationSheetError(
                f"{path} existe déjà (peut contenir des relectures) : utiliser --force."
            )
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.writer(handle, delimiter=";")
            writer.writerow((*_EXPORTED, *_REVIEWED))
            for c in clauses:
                detected = (c.clause_id, c.document_id, c.text, c.source, c.toxicity_type, c.level)
                writer.writerow([*detected, c.justification, "", "", "", ""])

    def read(self, path: Path) -> list[ReviewDecision]:
        try:
            with path.open(encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle, delimiter=";")
                if tuple(reader.fieldnames or ()) != (*_EXPORTED, *_REVIEWED):
                    raise VerificationSheetError(
                        f"Colonnes attendues : {';'.join((*_EXPORTED, *_REVIEWED))}"
                    )
                return [
                    ReviewDecision(
                        number, line["clause_id"], line["review_type"], line["review_level"],
                        line["review_comment"], line["annotator"],
                    )
                    for number, line in enumerate(reader, start=2)
                ]  # fmt: skip
        except OSError as error:
            raise VerificationSheetError(f"Feuille illisible : {path} ({error})") from error
