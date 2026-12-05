from collections.abc import Sequence
from pathlib import Path

import pytest

from etics.application.errors import VerificationSheetError
from etics.application.extraction_verification import VerificationRow
from etics.application.read_models import DocumentDetail, DocumentSummary
from etics.application.use_cases.verify_extraction import SampleForVerification
from tests.fakes.fakes import InMemoryApiQueries


class MemorySheet:
    def __init__(self) -> None:
        self.rows: list[VerificationRow] = []
        self.overwrite: bool | None = None

    def write(self, rows: Sequence[VerificationRow], path: Path, *, overwrite: bool) -> None:
        self.rows, self.overwrite = list(rows), overwrite

    def read(self, path: Path) -> list[VerificationRow]:
        return self.rows


def documents(count: int) -> tuple[list[DocumentSummary], list[DocumentDetail]]:
    summaries, details = [], []
    for i in range(1, count + 1):
        label = "toxique" if i % 2 else "non_toxique"
        summaries.append(DocumentSummary(i, f"{i}.pdf", "CDI", None, label, None, None, None))
        contract = {
            "job_title": f"poste {i}",
            "weekly_hours": None,
            "details": {"citations": {"job_title": {"quote": f"cité {i}"}}},
        }
        details.append(DocumentDetail(i, f"{i}.pdf", "CDI", None, None, label, "pdf", 1, contract))
    return summaries, details


def use_case(count: int, sheet: MemorySheet) -> SampleForVerification:
    summaries, details = documents(count)
    queries = InMemoryApiQueries(summaries, details)
    return SampleForVerification(queries=queries, sheet=sheet, fields=("job_title", "weekly_hours"))


def test_sample_is_spread_across_labels_with_extracted_value_and_citation() -> None:
    sheet = MemorySheet()

    count = use_case(10, sheet).execute(Path("s.csv"), nb_documents=4, seed=1, overwrite=False)

    assert count == 4
    assert len({row.document_id for row in sheet.rows}) == 4
    title = next(r for r in sheet.rows if r.field == "job_title")
    assert title.extracted == f"poste {title.document_id}"
    assert title.citation == f"cité {title.document_id}"
    assert all(r.truth == "" for r in sheet.rows)


def test_missing_field_is_written_with_an_empty_extracted_value() -> None:
    sheet = MemorySheet()

    use_case(2, sheet).execute(Path("s.csv"), nb_documents=2, seed=1, overwrite=False)

    assert {r.extracted for r in sheet.rows if r.field == "weekly_hours"} == {""}


def test_same_seed_draws_the_same_documents() -> None:
    first, second = MemorySheet(), MemorySheet()

    use_case(20, first).execute(Path("s.csv"), nb_documents=6, seed=7, overwrite=False)
    use_case(20, second).execute(Path("s.csv"), nb_documents=6, seed=7, overwrite=False)

    assert first.rows == second.rows


def test_empty_database_is_refused() -> None:
    with pytest.raises(VerificationSheetError):
        use_case(0, MemorySheet()).execute(Path("s.csv"), nb_documents=4, seed=1, overwrite=False)
