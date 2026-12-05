"""Erreurs propres à la couche application."""

from etics.domain.errors import EticsError


class ExtractionRejectedError(EticsError):
    """L'extraction d'un document est rejetée, avec un motif exploitable."""
