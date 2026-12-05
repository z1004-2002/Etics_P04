"""Objets-valeurs immuables du domaine."""

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from etics.domain.errors import InvalidValueError

MIN_LEVEL = 0
MAX_LEVEL = 100


class ToxicityType(StrEnum):
    HEALTHY = "saine"
    MORALLY_TOXIC = "toxique_moralement"
    LEGALLY_TOXIC = "toxique_juridiquement"


class ToxicityBand(StrEnum):
    LOW = "0-30"
    MEDIUM = "31-70"
    HIGH = "71-100"


@dataclass(frozen=True, order=True)
class ToxicityLevel:
    """Niveau de toxicité, entier de 0 à 100."""

    value: int

    def __post_init__(self) -> None:
        if not MIN_LEVEL <= self.value <= MAX_LEVEL:
            raise InvalidValueError(f"Niveau de toxicité hors 0-100 : {self.value}")

    @property
    def band(self) -> ToxicityBand:
        """Tranche : 0-30, 31-70 ou 71-100."""
        if self.value <= 30:
            return ToxicityBand.LOW
        if self.value <= 70:
            return ToxicityBand.MEDIUM
        return ToxicityBand.HIGH


class ContractType(StrEnum):
    CDI = "CDI"
    CDD = "CDD"
    INTERNSHIP = "stage"
    APPRENTICESHIP = "alternance"
    PART_TIME = "temps_partiel"


class Origin(StrEnum):
    REAL = "reel"
    TEMPLATE = "modele"
    GENERATED = "genere"


class Split(StrEnum):
    TRAIN = "train"
    DEV = "dev"
    TEST = "test"


class LabelDataset(StrEnum):
    TOXIC = "toxique"
    NON_TOXIC = "non_toxique"


class ChiffrageStatus(StrEnum):
    """Statut du chiffrage du salaire (jamais une valeur devinée)."""

    FIXED = "chiffre_fixe"
    RANGE = "fourchette"
    REFERS_TO_AGREEMENT = "renvoi_convention"
    UNSPECIFIED = "non_precise"
    NOT_CONVERTIBLE = "non_convertible"


class Periodicity(StrEnum):
    HOURLY = "horaire"
    WEEKLY = "hebdomadaire"
    MONTHLY = "mensuel"
    ANNUAL = "annuel"


class ClauseType(StrEnum):
    NON_COMPETE = "non_concurrence"
    MOBILITY = "mobilite"
    EXCLUSIVITY = "exclusivite"
    CONFIDENTIALITY = "confidentialite"
    TRAINING_REPAYMENT = "dedit_formation"
    INTELLECTUAL_PROPERTY = "propriete_intellectuelle"
    ON_CALL = "astreinte"
    REMOTE_WORK = "teletravail"
    DAY_PACKAGE = "forfait"
    OBJECTIVES = "objectifs"
    VARIABLE_PAY = "remuneration_variable"
    NON_SOLICITATION = "non_debauchage"
    DELEGATION = "delegation_pouvoirs"


class AssessmentSource(StrEnum):
    ANNOTATION = "annotation"
    RULES = "regles"
    EMBEDDINGS_ML = "embeddings_ml"
    LLM_ZERO = "llm_zero"
    LLM_FEWSHOT = "llm_fewshot"
    LLM_RAG = "llm_rag"
    LLM_RAG_FEWSHOT = "llm_rag_fewshot"


@dataclass(frozen=True)
class Money:
    """Montant avec devise ; décimal pour éviter les erreurs d'arrondi binaire."""

    amount: Decimal
    currency: str = "EUR"

    def __post_init__(self) -> None:
        if self.amount < 0:
            raise InvalidValueError(f"Montant négatif : {self.amount}")
