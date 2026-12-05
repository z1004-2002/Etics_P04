"""Port de rangement des fichiers bruts déposés (aucun accès fichier ici)."""

from typing import Protocol

from etics.application.dto import StoredDocument


class RawDocumentStore(Protocol):
    def save(self, filename: str, content: bytes) -> StoredDocument:
        """Range le fichier ; un contenu déjà présent n'est jamais dupliqué."""
        ...
