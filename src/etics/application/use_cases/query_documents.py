"""Consultation des documents, clauses et verdicts pour l'API (lecture seule)."""

from etics.application.errors import NotFoundError
from etics.application.ports.api_queries import ApiQueries
from etics.application.read_models import (
    ClauseWithAssessments,
    DisagreementRow,
    DocumentDetail,
    DocumentFilter,
    DocumentStats,
    DocumentSummary,
    MethodVerdict,
)
from etics.domain.services.document_verdict import DocumentVerdictPolicy
from etics.domain.value_objects import ToxicityLevel


class QueryDocuments:
    def __init__(
        self, *, queries: ApiQueries, policy: DocumentVerdictPolicy, disagreement_min_gap: int = 20
    ) -> None:
        self._queries = queries
        self._policy = policy
        self._disagreement_min_gap = disagreement_min_gap

    def document_stats(self) -> DocumentStats:
        return self._queries.document_stats()

    def list_disagreements(
        self, *, unverified_only: bool, limit: int, offset: int
    ) -> tuple[list[DisagreementRow], int]:
        return self._queries.list_disagreements(
            unverified_only=unverified_only,
            min_gap=self._disagreement_min_gap,
            limit=limit,
            offset=offset,
        )

    def list_documents(
        self, filters: DocumentFilter, *, limit: int, offset: int
    ) -> tuple[list[DocumentSummary], int]:
        return self._queries.list_documents(filters, limit=limit, offset=offset)

    def is_toxic(self, max_level: int | None) -> bool | None:
        """Verdict prédit d'après le niveau maximum ; `None` si aucune détection."""
        if max_level is None:
            return None
        return self._policy.decide([ToxicityLevel(max_level)]).is_toxic

    def get_document(self, document_id: int) -> DocumentDetail:
        detail = self._queries.get_document(document_id)
        if detail is None:
            raise NotFoundError(f"Document introuvable : {document_id}")
        return detail

    def get_clauses(self, document_id: int, source: str | None) -> list[ClauseWithAssessments]:
        clauses = self._queries.list_clauses(document_id, source)
        if clauses is None:
            raise NotFoundError(f"Document introuvable : {document_id}")
        return clauses

    def get_verdicts(self, document_id: int) -> list[MethodVerdict]:
        rows = self._queries.list_verdict_rows(document_id)
        if rows is None:
            raise NotFoundError(f"Document introuvable : {document_id}")
        return [MethodVerdict(row, self.is_toxic(row.max_level) is True) for row in rows]
