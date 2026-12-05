from pathlib import Path

import pytest

from etics.application.dto import IngestStatus
from etics.application.errors import UploadRejectedError
from etics.application.use_cases.analyze_uploaded_document import AnalyzeUploadedDocument
from tests.unit.application.test_ingest_folder import Setup


def test_analyzes_a_file_of_the_new_documents_folder(tmp_path: Path) -> None:
    (tmp_path / "nouveau.txt").write_text("contrat", encoding="utf-8")
    setup = Setup()

    item = AnalyzeUploadedDocument(ingest=setup.folder, directory=tmp_path).execute("nouveau.txt")

    assert item.status is IngestStatus.ACCEPTED
    assert [s.document.filename for s in setup.repository.saved.values()] == ["nouveau.txt"]
    assert item.label_dataset is None


def test_second_analysis_of_the_same_file_is_a_duplicate(tmp_path: Path) -> None:
    (tmp_path / "nouveau.txt").write_text("contrat", encoding="utf-8")
    use_case = AnalyzeUploadedDocument(ingest=Setup().folder, directory=tmp_path)
    use_case.execute("nouveau.txt")

    assert use_case.execute("nouveau.txt").status is IngestStatus.DUPLICATE


@pytest.mark.parametrize("name", ["../secret.txt", "absent.txt"])
def test_unknown_or_escaping_names_are_rejected(tmp_path: Path, name: str) -> None:
    use_case = AnalyzeUploadedDocument(ingest=Setup().folder, directory=tmp_path)

    with pytest.raises(UploadRejectedError):
        use_case.execute(name)
