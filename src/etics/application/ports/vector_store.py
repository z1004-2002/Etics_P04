"""Port de recherche vectorielle."""

from collections.abc import Sequence
from typing import Protocol

from etics.application.dto import VectorHit, VectorItem


class VectorStore(Protocol):
    def upsert(self, collection: str, items: Sequence[VectorItem]) -> None: ...

    def search(
        self, collection: str, query_embedding: tuple[float, ...], limit: int
    ) -> list[VectorHit]: ...
