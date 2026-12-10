"""Analyse d'un document déjà déposé : extraction anonymisée, LLM, qualité, chargement, puis
détection de toxicité par la méthode de production (document accepté seulement)."""

import dataclasses
from pathlib import Path

from etics.application.dto import IngestItem, IngestStatus
from etics.application.errors import UploadRejectedError
from etics.application.ports.document_detection import DocumentToxicityDetection
from etics.application.use_cases.ingest_folder import IngestFolder


class AnalyzeUploadedDocument:
    """Lance l'ingestion d'un fichier du dossier des nouveaux documents, puis sa détection."""

    def __init__(
        self, *, ingest: IngestFolder, detection: DocumentToxicityDetection, directory: Path
    ) -> None:
        self._ingest = ingest
        self._detection = detection
        self._directory = directory

    def execute(self, filename: str) -> IngestItem:
        path = self._locate(filename)
        item = self._ingest.execute_paths([path]).items[0]
        if item.status is IngestStatus.ACCEPTED and item.document_id is not None:
            item = dataclasses.replace(
                item, detection=self._detection.execute_document(item.document_id)
            )
        return item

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
