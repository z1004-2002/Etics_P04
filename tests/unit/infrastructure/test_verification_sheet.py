from pathlib import Path

import pytest

from etics.application.errors import VerificationSheetError
from etics.application.extraction_verification import VerificationRow
from etics.infrastructure.verification_sheet import CsvVerificationSheet

ROWS = [VerificationRow(7, "a.pdf", "job_title", "Chef; de projet", "dit « chef »", "")]


def test_rows_survive_a_write_then_read(tmp_path: Path) -> None:
    sheet, path = CsvVerificationSheet(), tmp_path / "s.csv"

    sheet.write(ROWS, path, overwrite=False)

    assert sheet.read(path) == ROWS


def test_existing_sheet_is_not_overwritten_without_force(tmp_path: Path) -> None:
    sheet, path = CsvVerificationSheet(), tmp_path / "s.csv"
    sheet.write(ROWS, path, overwrite=False)

    with pytest.raises(VerificationSheetError):
        sheet.write(ROWS, path, overwrite=False)


def test_sheet_with_unexpected_columns_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "s.csv"
    path.write_text("a;b\n1;2\n", encoding="utf-8")

    with pytest.raises(VerificationSheetError):
        CsvVerificationSheet().read(path)
