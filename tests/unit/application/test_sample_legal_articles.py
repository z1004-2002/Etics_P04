from collections.abc import Sequence
from pathlib import Path

import pytest

from etics.application.errors import VerificationSheetError
from etics.application.extraction_verification import VerificationRow
from etics.application.use_cases.sample_legal_articles import SampleLegalArticlesForVerification
from etics.domain.entities import LegalReference
from tests.fakes.fakes import InMemoryLegalReferenceRepository

ARTICLES = tuple(
    LegalReference(kind="article", name=f"L100{i}-1", text=f"texte {i}", ref_id=i)
    for i in range(1, 6)
)


class MemorySheet:
    def __init__(self) -> None:
        self.rows: list[VerificationRow] = []
        self.overwrite: bool | None = None

    def write(self, rows: Sequence[VerificationRow], path: Path, *, overwrite: bool) -> None:
        self.rows, self.overwrite = list(rows), overwrite

    def read(self, path: Path) -> list[VerificationRow]:
        return self.rows


def use_case(sheet: MemorySheet) -> SampleLegalArticlesForVerification:
    repository = InMemoryLegalReferenceRepository(ARTICLES)
    return SampleLegalArticlesForVerification(repository=repository, sheet=sheet)


def test_writes_one_row_per_sampled_article_with_its_text() -> None:
    sheet = MemorySheet()

    count = use_case(sheet).execute(Path("s.csv"), n=3, seed=1, overwrite=False)

    assert count == 3
    assert len(sheet.rows) == 3
    assert all(row.extracted.startswith("texte ") for row in sheet.rows)
    assert all(row.truth == "" for row in sheet.rows)


def test_same_seed_draws_the_same_articles() -> None:
    first, second = MemorySheet(), MemorySheet()

    use_case(first).execute(Path("s.csv"), n=3, seed=7, overwrite=False)
    use_case(second).execute(Path("s.csv"), n=3, seed=7, overwrite=False)

    assert first.rows == second.rows


def test_asking_for_more_than_available_returns_them_all() -> None:
    count = use_case(MemorySheet()).execute(Path("s.csv"), n=50, seed=1, overwrite=False)

    assert count == len(ARTICLES)


def test_empty_database_is_refused() -> None:
    repository = InMemoryLegalReferenceRepository()
    use = SampleLegalArticlesForVerification(repository=repository, sheet=MemorySheet())

    with pytest.raises(VerificationSheetError):
        use.execute(Path("s.csv"), n=5, seed=1, overwrite=False)
