"""Erreurs propres à la couche application."""

from etics.domain.errors import EticsError


class ExtractionRejectedError(EticsError):
    """L'extraction d'un document est rejetée, avec un motif exploitable."""


class TextExtractionError(EticsError):
    """Le texte d'un fichier n'a pas pu être extrait (format, fichier vide ou illisible)."""
