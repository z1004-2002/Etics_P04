"""Rangement des fichiers bruts déposés dans un dossier (ex. `dataset/new`)."""

import hashlib
import logging
from pathlib import Path

from etics.application.dto import StoredDocument

logger = logging.getLogger(__name__)


class FileSystemRawDocumentStore:
    """Écrit les fichiers dans un dossier ; idempotent sur le contenu (sha256)."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def save(self, filename: str, content: bytes) -> StoredDocument:
        sha256 = hashlib.sha256(content).hexdigest()
        self._directory.mkdir(parents=True, exist_ok=True)
        existing = self._find_same_content(sha256)
        if existing is not None:
            logger.info("Contenu déjà présent : %s", existing.name)
            return StoredDocument(existing.name, sha256, already_present=True)
        target = self._free_path(filename)
        target.write_bytes(content)
        logger.info("Document enregistré : %s", target)
        return StoredDocument(target.name, sha256, already_present=False)

    def _find_same_content(self, sha256: str) -> Path | None:
        for path in sorted(self._directory.iterdir()):
            if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == sha256:
                return path
        return None

    def _free_path(self, filename: str) -> Path:
        """Même nom mais contenu différent : suffixe `_2`, `_3`… (jamais d'écrasement)."""
        candidate = self._directory / filename
        stem, suffix, counter = candidate.stem, candidate.suffix, 2
        while candidate.exists():
            candidate = self._directory / f"{stem}_{counter}{suffix}"
            counter += 1
        return candidate
