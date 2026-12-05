"""Dépôt de substitution quand `DATABASE_URL` est absent : toute utilisation échoue clairement."""

from etics.application.dto import IngestedDocument
from etics.application.errors import ConfigurationError

MESSAGE = "DATABASE_URL n'est pas défini (voir .env.example) : la base est requise."


class UnconfiguredIngestionRepository:
    def find_document_id_by_sha256(self, sha256: str) -> int | None:
        raise ConfigurationError(MESSAGE)

    def save(self, ingested: IngestedDocument) -> int:
        raise ConfigurationError(MESSAGE)
