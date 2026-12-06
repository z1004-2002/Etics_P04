"""Ports de persistance (aucun type SQL ici)."""

from collections.abc import Sequence
from typing import Protocol

from etics.application.dto import IngestedDocument
from etics.domain.entities import LegalReference, QualityCheck, ToxicityAssessment


class IngestionRepository(Protocol):
    def find_document_id_by_sha256(self, sha256: str) -> int | None: ...

    def save(self, ingested: IngestedDocument) -> int:
        """Enregistre document, clauses et contrat en une transaction ; renvoie `document_id`."""
        ...


class ToxicityRepository(Protocol):
    def save(self, assessments: Sequence[ToxicityAssessment]) -> None: ...

    def list_for_clause(self, clause_id: int) -> list[ToxicityAssessment]: ...


class LegalReferenceRepository(Protocol):
    def upsert(self, references: Sequence[LegalReference]) -> int: ...

    def list_values(self) -> list[LegalReference]: ...

    def list_articles(self) -> list[LegalReference]: ...


class QualityCheckRepository(Protocol):
    def add(self, checks: Sequence[QualityCheck]) -> None: ...
