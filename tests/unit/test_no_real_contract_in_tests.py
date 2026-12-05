"""Garde-fou : aucun fichier de `tests/` ne doit être une copie d'un contrat de `dataset/`."""

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _files(folder: Path) -> list[Path]:
    """Fichiers non vides (les `__init__.py` et `.gitkeep` vides ne sont pas des contrats)."""
    return [p for p in folder.rglob("*") if p.is_file() and p.stat().st_size > 0]


def test_no_file_under_tests_is_a_copy_of_a_dataset_contract() -> None:
    dataset = {_sha256(p) for p in _files(ROOT / "dataset")}
    copies = [p.relative_to(ROOT) for p in _files(ROOT / "tests") if _sha256(p) in dataset]

    assert copies == [], f"contrat(s) réel(s) copié(s) dans tests/ : {copies}"
