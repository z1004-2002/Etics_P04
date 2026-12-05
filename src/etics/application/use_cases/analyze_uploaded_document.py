"""Analyse d'un document déjà déposé : extraction anonymisée, LLM, qualité, chargement."""

from pathlib import Path

from etics.application.dto import IngestItem
from etics.application.errors import UploadRejectedError
from etics.application.use_cases.ingest_folder import IngestFolder


class AnalyzeUploadedDocument:
    """Lance l'ingestion d'un fichier du dossier des nouveaux documents."""

    def __init__(self, *, ingest: IngestFolder, directory: Path) -> None:
        self._ingest = ingest
        self._directory = directory

    def execute(self, filename: str) -> IngestItem:
        path = self._locate(filename)
        return self._ingest.execute_paths([path]).items[0]

    def _locate(self, filename: str) -> Path:
        """Le nom doit désigner un fichier du dossier (jamais un chemin ailleurs)."""
        if Path(filename).name != filename:
            raise UploadRejectedError("Nom de fichier invalide.")
        path = self._directory / filename
        if not path.is_file():
            raise UploadRejectedError(
                f"Fichier introuvable dans les nouveaux documents : {filename}"
            )
        return path
