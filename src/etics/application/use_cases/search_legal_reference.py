"""Recherche sémantique dans le référentiel juridique."""

from etics.application.dto import VectorHit
from etics.application.ports.embedder import Embedder
from etics.application.ports.vector_store import VectorStore
from etics.application.use_cases.load_legal_reference import LEGAL_COLLECTION


class SearchLegalReference:
    def __init__(self, *, embedder: Embedder, store: VectorStore) -> None:
        self._embedder = embedder
        self._store = store

    def execute(self, query: str, *, limit: int = 5) -> list[VectorHit]:
        return self._store.search(LEGAL_COLLECTION, self._embedder.embed_query(query), limit)
