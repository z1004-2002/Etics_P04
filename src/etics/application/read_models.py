"""Modèles de lecture des documents analysés (textes anonymisés, aucun type SQL)."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class DocumentRef:
    document_id: int
    filename: str
    clause_count: int


@dataclass(frozen=True)
class ClauseView:
    clause_id: int
    position: int
    text: str
    title: str | None = None
    clause_type: str | None = None


@dataclass(frozen=True)
class DocumentContext:
    """Ce que l'on sait d'un document analysé : champs du contrat et clauses."""

    document_id: int
    filename: str
    contract: Mapping[str, Any] | None
    clauses: tuple[ClauseView, ...]
