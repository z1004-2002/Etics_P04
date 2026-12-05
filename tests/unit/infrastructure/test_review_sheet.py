from pathlib import Path

import pytest

from etics.application.errors import VerificationSheetError
from etics.application.review_sample import FlaggedClause
from etics.infrastructure.review_sheet import CsvReviewSheet

CLAUSE = FlaggedClause(7, 1, "Texte; avec « guillemets »", "regles", "toxique_moralement", 55, "x")


def test_exported_sheet_has_empty_review_columns_that_read_back_as_unreviewed(
    tmp_path: Path,
) -> None:
    sheet, path = CsvReviewSheet(), tmp_path / "r.csv"

    sheet.write([CLAUSE], path, overwrite=False)
    decisions = sheet.read(path)

    assert [(d.clause_id, d.toxicity_type, d.level) for d in decisions] == [("7", "", "")]


def test_existing_review_sheet_is_not_overwritten_without_force(tmp_path: Path) -> None:
    sheet, path = CsvReviewSheet(), tmp_path / "r.csv"
    sheet.write([CLAUSE], path, overwrite=False)

    with pytest.raises(VerificationSheetError):
        sheet.write([CLAUSE], path, overwrite=False)


def test_exported_sheet_does_not_reveal_the_folder_label(tmp_path: Path) -> None:
    sheet, path = CsvReviewSheet(), tmp_path / "r.csv"

    sheet.write([CLAUSE], path, overwrite=False)

    assert "label" not in path.read_text(encoding="utf-8-sig").splitlines()[0]
