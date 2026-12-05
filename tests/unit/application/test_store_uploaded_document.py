import pytest

from etics.application.dto import UploadStatus
from etics.application.errors import UploadRejectedError
from etics.application.use_cases.store_uploaded_document import StoreUploadedDocument
from tests.fakes.fakes import InMemoryRawDocumentStore


def _use_case(store: InMemoryRawDocumentStore, max_bytes: int = 1024) -> StoreUploadedDocument:
    return StoreUploadedDocument(
        store=store, allowed_extensions=(".pdf", ".txt"), max_bytes=max_bytes
    )


def test_saves_a_valid_file() -> None:
    store = InMemoryRawDocumentStore()

    result = _use_case(store).execute("contrat.pdf", b"contenu")

    assert result.status is UploadStatus.SAVED
    assert store.files == {"contrat.pdf": b"contenu"}


def test_same_content_is_reported_as_duplicate() -> None:
    store = InMemoryRawDocumentStore()
    use_case = _use_case(store)
    use_case.execute("a.pdf", b"contenu")

    result = use_case.execute("b.pdf", b"contenu")

    assert result.status is UploadStatus.DUPLICATE
    assert result.filename == "a.pdf"
    assert list(store.files) == ["a.pdf"]


def test_dry_run_checks_without_saving() -> None:
    store = InMemoryRawDocumentStore()

    result = _use_case(store).execute("contrat.pdf", b"contenu", dry_run=True)

    assert result.status is UploadStatus.CHECKED
    assert store.files == {}


def test_path_components_are_removed_from_the_name() -> None:
    store = InMemoryRawDocumentStore()

    result = _use_case(store).execute("../../etc/passwd.txt", b"x")

    assert result.filename == "passwd.txt"


@pytest.mark.parametrize(
    ("filename", "content", "message"),
    [
        ("contrat.exe", b"x", "Format non pris en charge"),
        ("contrat.pdf", b"", "Fichier vide"),
        ("contrat.pdf", b"x" * 2048, "trop volumineux"),
        ("   ", b"x", "Nom de fichier"),
    ],
)
def test_invalid_files_are_rejected_with_a_reason(
    filename: str, content: bytes, message: str
) -> None:
    store = InMemoryRawDocumentStore()

    with pytest.raises(UploadRejectedError, match=message):
        _use_case(store).execute(filename, content)

    assert store.files == {}
