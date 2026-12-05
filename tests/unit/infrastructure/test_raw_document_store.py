from pathlib import Path

from etics.infrastructure.raw_document_store import FileSystemRawDocumentStore


def test_creates_the_directory_and_writes_the_file(tmp_path: Path) -> None:
    store = FileSystemRawDocumentStore(tmp_path / "new")

    stored = store.save("contrat.pdf", b"abc")

    assert (tmp_path / "new" / "contrat.pdf").read_bytes() == b"abc"
    assert not stored.already_present


def test_same_content_is_not_written_twice(tmp_path: Path) -> None:
    store = FileSystemRawDocumentStore(tmp_path)
    store.save("a.pdf", b"abc")

    stored = store.save("b.pdf", b"abc")

    assert stored.already_present
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a.pdf"]


def test_same_name_with_different_content_never_overwrites(tmp_path: Path) -> None:
    store = FileSystemRawDocumentStore(tmp_path)
    store.save("a.pdf", b"one")

    stored = store.save("a.pdf", b"two")

    assert stored.filename == "a_2.pdf"
    assert (tmp_path / "a.pdf").read_bytes() == b"one"
