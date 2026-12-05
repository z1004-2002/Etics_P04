"""Erreurs métier du domaine."""


class EticsError(Exception):
    """Racine de toutes les erreurs métier ETICS."""


class InvalidValueError(EticsError):
    """Une valeur est hors de son domaine de validité."""


class NotConvertibleError(EticsError):
    """Une conversion demandée n'a pas de sens (ex. net vers brut)."""
