"""Dépôt de substitution quand `DATABASE_URL` est absent : toute utilisation échoue clairement."""

from collections.abc import Sequence

from etics.application.dto import IngestedDocument
from etics.application.errors import ConfigurationError
from etics.domain.entities import LegalReference

MESSAGE = "DATABASE_URL n'est pas défini (voir .env.example) : la base est requise."


class UnconfiguredIngestionRepository:
    def find_document_id_by_sha256(self, sha256: str) -> int | None:
        raise ConfigurationError(MESSAGE)

    def save(self, ingested: IngestedDocument) -> int:
        raise ConfigurationError(MESSAGE)


class UnconfiguredLegalReferenceRepository:
    def upsert(self, references: Sequence[LegalReference]) -> int:
        raise ConfigurationError(MESSAGE)
