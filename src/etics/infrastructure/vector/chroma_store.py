"""Recherche vectorielle persistante avec ChromaDB (similarité cosinus)."""

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import chromadb

from etics.application.dto import VectorHit, VectorItem

_COSINE = {"hnsw:space": "cosine"}


class ChromaStore:
    """Une collection Chroma par nom ; `upsert` est idempotent sur l'identifiant."""

    def __init__(self, path: Path) -> None:
        path.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(path))

    def _collection(self, name: str) -> Any:
        return self._client.get_or_create_collection(name, metadata=_COSINE)

    def upsert(self, collection: str, items: Sequence[VectorItem]) -> None:
        if not items:
            return
        self._collection(collection).upsert(
            ids=[item.item_id for item in items],
            embeddings=[list(item.embedding) for item in items],
            documents=[item.text for item in items],
            metadatas=[dict(item.metadata) or None for item in items],
        )

    def search(
        self, collection: str, query_embedding: tuple[float, ...], limit: int
    ) -> list[VectorHit]:
        target = self._collection(collection)
        if target.count() == 0:
            return []
        result = target.query(
            query_embeddings=[list(query_embedding)],
            n_results=min(limit, target.count()),
            include=["documents", "metadatas", "distances"],
        )
        return [
            # Distance cosinus → score de similarité (1 = identique).
            VectorHit(item_id, document, 1.0 - distance, dict(metadata or {}))
            for item_id, document, metadata, distance in zip(
                result["ids"][0],
                result["documents"][0],
                result["metadatas"][0],
                result["distances"][0],
                strict=True,
            )
        ]
