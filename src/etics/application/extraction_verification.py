"""Vérification manuelle de l'extraction : lignes de la feuille et exactitude par champ."""

import re
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

# Valeur à saisir dans `true_value` quand le contrat ne contient réellement pas l'information.
ABSENT = "ABSENT"


@dataclass(frozen=True)
class VerificationRow:
    """Un champ extrait d'un document ; `truth` vide = pas encore vérifié."""

    document_id: int
    filename: str
    field: str
    extracted: str  # vide si le champ n'a pas été extrait
    citation: str
    truth: str = ""


@dataclass(frozen=True)
class FieldAccuracy:
    field: str
    verified: int
    correct: int
    unverified: int

    @property
    def accuracy(self) -> float | None:
        return self.correct / self.verified if self.verified else None


def _normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip().casefold()


def _number(value: str) -> Decimal | None:
    try:
        return Decimal(value.replace(",", ".").replace(" ", ""))
    except InvalidOperation:
        return None


def values_match(extracted: str, truth: str) -> bool:
    """Texte comparé sans casse ni espaces superflus ; nombres comparés par valeur."""
    if _normalize(truth) == _normalize(ABSENT):
        return not extracted.strip()
    if not extracted.strip():
        return False
    left, right = _number(extracted), _number(truth)
    if left is not None and right is not None:
        return left == right
    return _normalize(extracted) == _normalize(truth)


def compute_accuracy(rows: Sequence[VerificationRow]) -> tuple[FieldAccuracy, ...]:
    verified: dict[str, int] = defaultdict(int)
    correct: dict[str, int] = defaultdict(int)
    unverified: dict[str, int] = defaultdict(int)
    for row in rows:
        if not row.truth.strip():
            unverified[row.field] += 1
            continue
        verified[row.field] += 1
        correct[row.field] += values_match(row.extracted, row.truth)
    names = sorted({row.field for row in rows})
    return tuple(FieldAccuracy(n, verified[n], correct[n], unverified[n]) for n in names)
