"""Ratio du taux horaire au SMIC."""

from decimal import Decimal

from etics.domain.errors import InvalidValueError


class SmicRatio:
    """Ratio taux horaire ÷ valeur de référence ; la valeur vient d'un paramètre, jamais du code."""

    def compute(self, hourly_rate: Decimal, reference_hourly: Decimal) -> Decimal:
        if reference_hourly <= 0:
            raise InvalidValueError(f"Valeur de référence invalide : {reference_hourly}")
        return hourly_rate / reference_hourly
