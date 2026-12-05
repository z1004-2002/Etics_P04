"""Port de calcul d'embeddings."""

from collections.abc import Sequence
from typing import Protocol


class Embedder(Protocol):
    def embed_passages(self, texts: Sequence[str]) -> list[tuple[float, ...]]: ...

    def embed_query(self, text: str) -> tuple[float, ...]: ...
