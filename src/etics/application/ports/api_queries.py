"""Port de lecture de l'API : documents, contrat, clauses et résultats de détection."""

from typing import Protocol

from etics.application.read_models import (
    ClauseWithAssessments,
    DocumentDetail,
    DocumentFilter,
    DocumentSummary,
    MethodVerdictRow,
)


class ApiQueries(Protocol):
    def list_documents(
        self, filters: DocumentFilter, *, limit: int, offset: int
    ) -> tuple[list[DocumentSummary], int]:
        """Page de documents et nombre total correspondant aux filtres."""
        ...

    def get_document(self, document_id: int) -> DocumentDetail | None: ...

    def list_clauses(
        self, document_id: int, source: str | None
    ) -> list[ClauseWithAssessments] | None:
        """Clauses ordonnées avec leurs résultats ; `None` si le document n'existe pas."""
        ...

    def list_verdict_rows(self, document_id: int) -> list[MethodVerdictRow] | None: ...

    def clause_exists(self, clause_id: int) -> bool: ...


class HealthProbe(Protocol):
    def database_status(self) -> str:
        """`ok`, `non_configuree` ou `indisponible`."""
        ...
