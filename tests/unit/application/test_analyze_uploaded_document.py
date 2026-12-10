from pathlib import Path

import pytest

from etics.application.dto import DocumentDetection, IngestStatus
from etics.application.errors import UploadRejectedError
from etics.application.use_cases.analyze_uploaded_document import AnalyzeUploadedDocument
from tests.fakes.fakes import FakeDocumentToxicityDetection
from tests.unit.application.test_ingest_folder import Setup

RESULT = DocumentDetection(
    document_id=1,
    filename="nouveau.txt",
    label_dataset=None,
    nb_clauses=1,
    nb_saved=1,
    verdict_level=70,
    verdict_is_toxic=True,
)


def test_analyzes_a_file_of_the_new_documents_folder(tmp_path: Path) -> None:
    (tmp_path / "nouveau.txt").write_text("contrat", encoding="utf-8")
    setup = Setup()
    detection = FakeDocumentToxicityDetection(RESULT)

    item = AnalyzeUploadedDocument(
        ingest=setup.folder, detection=detection, directory=tmp_path
    ).execute("nouveau.txt")

    assert item.status is IngestStatus.ACCEPTED
    assert [s.document.filename for s in setup.repository.saved.values()] == ["nouveau.txt"]
    assert item.label_dataset is None


def test_an_accepted_document_is_detected_right_away(tmp_path: Path) -> None:
    (tmp_path / "nouveau.txt").write_text("contrat", encoding="utf-8")
    detection = FakeDocumentToxicityDetection(RESULT)

    item = AnalyzeUploadedDocument(
        ingest=Setup().folder, detection=detection, directory=tmp_path
    ).execute("nouveau.txt")

    assert detection.calls == [item.document_id]
    assert item.detection == RESULT


def test_second_analysis_of_the_same_file_is_a_duplicate_and_is_not_redetected(
    tmp_path: Path,
) -> None:
    (tmp_path / "nouveau.txt").write_text("contrat", encoding="utf-8")
    detection = FakeDocumentToxicityDetection(RESULT)
    use_case = AnalyzeUploadedDocument(
        ingest=Setup().folder, detection=detection, directory=tmp_path
    )
    use_case.execute("nouveau.txt")

    second = use_case.execute("nouveau.txt")

    assert second.status is IngestStatus.DUPLICATE
    assert second.detection is None
    assert len(detection.calls) == 1


@pytest.mark.parametrize("name", ["../secret.txt", "absent.txt"])
def test_unknown_or_escaping_names_are_rejected(tmp_path: Path, name: str) -> None:
    detection = FakeDocumentToxicityDetection(RESULT)
    use_case = AnalyzeUploadedDocument(
        ingest=Setup().folder, detection=detection, directory=tmp_path
    )

    with pytest.raises(UploadRejectedError):
        use_case.execute(name)

    assert detection.calls == []
