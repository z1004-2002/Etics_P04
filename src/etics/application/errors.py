"""Erreurs propres à la couche application."""

from etics.domain.errors import EticsError


class ExtractionRejectedError(EticsError):
    """L'extraction d'un document est rejetée, avec un motif exploitable."""


class TextExtractionError(EticsError):
    """Le texte d'un fichier n'a pas pu être extrait (format, fichier vide ou illisible)."""


class LLMBudgetExceededError(EticsError):
    """Un plafond (`LLM_MAX_CALLS_PER_RUN` ou `LLM_TOKEN_BUDGET`) est atteint."""


class LLMUnavailableError(EticsError):
    """Le service LLM reste indisponible après les reprises autorisées."""


class LLMResponseError(EticsError):
    """La réponse du LLM n'est pas un JSON exploitable."""


class ConfigurationError(EticsError):
    """Un paramètre ou un fichier de configuration est manquant ou invalide."""


class UploadRejectedError(EticsError):
    """Un fichier déposé est refusé, avec un motif exploitable (format, taille, nom)."""


class NotFoundError(EticsError):
    """Une ressource demandée n'existe pas."""


class DetectionRejectedError(EticsError):
    """La réponse d'un détecteur est rejetée pour une clause, avec un motif exploitable."""


class EvaluationRefusedError(EticsError):
    """L'évaluation est refusée : jeu de données incohérent (fuite, classe absente) ou garde-fou."""


class VerificationSheetError(EticsError):
    """La feuille de vérification manuelle est illisible, incomplète ou protégée."""


class DatasetBlockedError(EticsError):
    """Le jeu de données présente une fuite bloquante (ex. un groupe dans les deux dossiers)."""
