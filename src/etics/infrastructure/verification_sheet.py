"""Feuille de vérification en CSV (séparateur `;`, UTF-8 avec BOM pour ouverture dans Excel)."""

import csv
from collections.abc import Sequence
from pathlib import Path

from etics.application.errors import VerificationSheetError
from etics.application.extraction_verification import VerificationRow

_COLUMNS = ("document_id", "filename", "field", "extracted_value", "citation", "true_value")


class CsvVerificationSheet:
    def write(self, rows: Sequence[VerificationRow], path: Path, *, overwrite: bool) -> None:
        if path.exists() and not overwrite:
            raise VerificationSheetError(
                f"{path} existe déjà (peut contenir des vérifications) : utiliser --force."
            )
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.writer(handle, delimiter=";")
            writer.writerow(_COLUMNS)
            for row in rows:
                writer.writerow(
                    [
                        row.document_id,
                        row.filename,
                        row.field,
                        row.extracted,
                        row.citation,
                        row.truth,
                    ]
                )

    def read(self, path: Path) -> list[VerificationRow]:
        try:
            with path.open(encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle, delimiter=";")
                if tuple(reader.fieldnames or ()) != _COLUMNS:
                    raise VerificationSheetError(f"Colonnes attendues : {';'.join(_COLUMNS)}")
                return [_parse(line, number) for number, line in enumerate(reader, start=2)]
        except OSError as error:
            raise VerificationSheetError(f"Feuille illisible : {path} ({error})") from error


def _parse(line: dict[str, str], number: int) -> VerificationRow:
    try:
        document_id = int(line["document_id"])
    except ValueError as error:
        raise VerificationSheetError(f"Ligne {number} : document_id invalide") from error
    return VerificationRow(
        document_id,
        line["filename"],
        line["field"],
        line["extracted_value"],
        line["citation"],
        line["true_value"],
    )
