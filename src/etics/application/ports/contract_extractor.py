"""Port d'extraction des clauses et des champs du contrat (implémenté par `ExtractContract`)."""

from typing import Protocol

from etics.application.dto import AnonymizedDocument, ContractExtraction


class ContractExtractor(Protocol):
    def extract_from(self, document: AnonymizedDocument) -> ContractExtraction:
        """Clauses et champs du contrat ; lève `ExtractionRejectedError` si rejet."""
        ...
