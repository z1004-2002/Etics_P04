import pytest

from etics.application.errors import NotFoundError
from etics.application.read_models import ClauseView, DocumentContext
from etics.application.use_cases.browse_documents import BrowseDocuments
from tests.fakes.fakes import InMemoryDocumentQueries

CONTEXT = DocumentContext(3, "a.pdf", {"employer_name": "ACME"}, (ClauseView(1, 1, "texte"),))


def test_lists_analyzed_documents() -> None:
    use_case = BrowseDocuments(queries=InMemoryDocumentQueries([CONTEXT]))

    refs = use_case.list_documents()

    assert [(r.document_id, r.filename, r.clause_count) for r in refs] == [(3, "a.pdf", 1)]


def test_returns_the_context_of_a_document() -> None:
    use_case = BrowseDocuments(queries=InMemoryDocumentQueries([CONTEXT]))

    assert use_case.get_context(3).contract == {"employer_name": "ACME"}


def test_unknown_document_is_not_found() -> None:
    with pytest.raises(NotFoundError):
        BrowseDocuments(queries=InMemoryDocumentQueries()).get_context(99)
