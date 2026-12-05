"""Port de consultation (lecture seule) des documents analysés."""

from typing import Protocol

from etics.application.read_models import DocumentContext, DocumentRef


class DocumentQueries(Protocol):
    def list_documents(self, *, limit: int) -> list[DocumentRef]: ...

    def get_context(self, document_id: int) -> DocumentContext | None: ...
