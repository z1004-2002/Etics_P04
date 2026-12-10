"""Port : déclenche la détection de toxicité d'un document déjà chargé en base, par identifiant."""

from typing import Protocol

from etics.application.dto import DocumentDetection


class DocumentToxicityDetection(Protocol):
    """Ce qu'`AnalyzeUploadedDocument` appelle juste après le chargement d'un nouveau document."""

    def execute_document(self, document_id: int) -> DocumentDetection: ...
