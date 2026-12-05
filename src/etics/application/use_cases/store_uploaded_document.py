"""Réception d'un nouveau document : contrôles, puis rangement (sans analyse ni LLM)."""

import hashlib
import re
from collections.abc import Collection
from pathlib import PurePath

from etics.application.dto import UploadResult, UploadStatus
from etics.application.errors import UploadRejectedError
from etics.application.ports.raw_document_store import RawDocumentStore

_UNSAFE_CHARS = re.compile(r"[^\w.\- ]+")


class StoreUploadedDocument:
    """Valide un fichier déposé puis le range ; `dry_run` contrôle sans rien écrire."""

    def __init__(
        self, *, store: RawDocumentStore, allowed_extensions: Collection[str], max_bytes: int
    ) -> None:
        self._store = store
        self._allowed_extensions = {ext.lower() for ext in allowed_extensions}
        self._max_bytes = max_bytes

    @property
    def max_bytes(self) -> int:
        return self._max_bytes

    def execute(self, filename: str, content: bytes, *, dry_run: bool = False) -> UploadResult:
        clean_name = self._clean_name(filename)
        self._check_content(content)
        if dry_run:
            return UploadResult(
                UploadStatus.CHECKED, clean_name, hashlib.sha256(content).hexdigest()
            )
        stored = self._store.save(clean_name, content)
        status = UploadStatus.DUPLICATE if stored.already_present else UploadStatus.SAVED
        return UploadResult(status, stored.filename, stored.sha256)

    def _clean_name(self, filename: str) -> str:
        """Nom sans chemin ni caractère risqué ; l'extension doit être prise en charge."""
        path = PurePath(filename.replace("\\", "/"))
        name = _UNSAFE_CHARS.sub("_", path.name).strip(" .")
        if not name:
            raise UploadRejectedError("Nom de fichier absent ou invalide.")
        if PurePath(name).suffix.lower() not in self._allowed_extensions:
            allowed = ", ".join(sorted(self._allowed_extensions))
            raise UploadRejectedError(f"Format non pris en charge (acceptés : {allowed}).")
        return name

    def _check_content(self, content: bytes) -> None:
        if not content:
            raise UploadRejectedError("Fichier vide.")
        if len(content) > self._max_bytes:
            raise UploadRejectedError(
                f"Fichier trop volumineux (maximum {self._max_bytes // (1024 * 1024)} Mo)."
            )
