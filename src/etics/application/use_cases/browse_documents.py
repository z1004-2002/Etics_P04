"""Consultation des documents analysés (lecture seule)."""

from etics.application.errors import NotFoundError
from etics.application.ports.document_queries import DocumentQueries
from etics.application.read_models import DocumentContext, DocumentRef

MAX_LISTED_DOCUMENTS = 200


class BrowseDocuments:
    def __init__(self, *, queries: DocumentQueries) -> None:
        self._queries = queries

    def list_documents(self) -> list[DocumentRef]:
        return self._queries.list_documents(limit=MAX_LISTED_DOCUMENTS)

    def get_context(self, document_id: int) -> DocumentContext:
        context = self._queries.get_context(document_id)
        if context is None:
            raise NotFoundError(f"Document introuvable : {document_id}")
        return context
