"""Normalisation des salaires : montant brut → équivalent temps plein et taux horaire."""

from dataclasses import dataclass
from decimal import Decimal

from etics.domain.errors import InvalidValueError
from etics.domain.value_objects import ChiffrageStatus, Periodicity

# Conventions de calcul fixées par le cahier des charges (pas des seuils légaux).
FULL_TIME_WEEKLY_HOURS = Decimal(35)
WEEKS_PER_YEAR = Decimal(52)
MONTHS_PER_YEAR = Decimal(12)
_WEEKS_PER_MONTH = WEEKS_PER_YEAR / MONTHS_PER_YEAR


@dataclass(frozen=True)
class SalaryInput:
    """Salaire tel qu'extrait du contrat (aucune valeur devinée)."""

    amount: Decimal | None = None
    amount_max: Decimal | None = None
    periodicity: Periodicity | None = None
    weekly_hours: Decimal | None = None
    months_in_year: int = 12
    is_gross: bool = True
    is_day_package: bool = False
    refers_to_agreement: bool = False


@dataclass(frozen=True)
class SalaryResult:
    """Résultat du chiffrage ; `*_max` n'est renseigné que pour une fourchette."""

    status: ChiffrageStatus
    monthly_full_time: Decimal | None = None
    hourly_rate: Decimal | None = None
    monthly_full_time_max: Decimal | None = None
    hourly_rate_max: Decimal | None = None


class SalaryNormalizer:
    """Calcule le mensuel équivalent temps plein et le taux horaire."""

    def normalize(self, salary: SalaryInput) -> SalaryResult:
        status = self._blocking_status(salary)
        if status is not None:
            return SalaryResult(status=status)
        assert salary.amount is not None  # garanti par _blocking_status
        assert salary.periodicity is not None
        low = self._convert(salary.amount, salary)
        if salary.amount_max is None:
            return SalaryResult(ChiffrageStatus.FIXED, low[0], low[1])
        high = self._convert(salary.amount_max, salary)
        return SalaryResult(ChiffrageStatus.RANGE, low[0], low[1], high[0], high[1])

    @staticmethod
    def _blocking_status(salary: SalaryInput) -> ChiffrageStatus | None:
        """Statut sans calcul possible, ou `None` si on peut convertir."""
        if salary.is_day_package:
            return ChiffrageStatus.NOT_CONVERTIBLE
        if salary.amount is None:
            if salary.refers_to_agreement:
                return ChiffrageStatus.REFERS_TO_AGREEMENT
            return ChiffrageStatus.UNSPECIFIED
        if not salary.is_gross or salary.periodicity is None:
            return ChiffrageStatus.NOT_CONVERTIBLE
        return None

    def _convert(self, amount: Decimal, salary: SalaryInput) -> tuple[Decimal, Decimal | None]:
        """Renvoie (mensuel équivalent temps plein, taux horaire ou `None`)."""
        if amount < 0:
            raise InvalidValueError(f"Montant négatif : {amount}")
        hours = salary.weekly_hours
        if hours is not None and hours <= 0:
            raise InvalidValueError(f"Durée hebdomadaire invalide : {hours}")
        assert salary.periodicity is not None
        if salary.periodicity is Periodicity.HOURLY:
            return amount * FULL_TIME_WEEKLY_HOURS * _WEEKS_PER_MONTH, amount
        monthly = self._to_monthly(amount, salary.periodicity, salary.months_in_year)
        full_time = monthly * FULL_TIME_WEEKLY_HOURS / (hours or FULL_TIME_WEEKLY_HOURS)
        hourly = None if hours is None else monthly / (hours * _WEEKS_PER_MONTH)
        return full_time, hourly

    @staticmethod
    def _to_monthly(amount: Decimal, periodicity: Periodicity, months_in_year: int) -> Decimal:
        if periodicity is Periodicity.ANNUAL:
            if months_in_year <= 0:
                raise InvalidValueError(f"Nombre de mois invalide : {months_in_year}")
            return amount / months_in_year
        if periodicity is Periodicity.WEEKLY:
            return amount * _WEEKS_PER_MONTH
        return amount
