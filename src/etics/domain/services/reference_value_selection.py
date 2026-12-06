"""Sélection de la valeur de référence applicable à une date donnée."""

from collections.abc import Sequence
from datetime import date

from etics.domain.entities import LegalReference

VALUE_KIND = "valeur"


class SelectReferenceValue:
    """Choisit, parmi les valeurs sourcées, celle dont la période couvre la date demandée."""

    def select(
        self, references: Sequence[LegalReference], *, name: str, as_of: date
    ) -> LegalReference | None:
        candidates = [r for r in references if self._applies(r, name, as_of)]
        if not candidates:
            return None
        return max(candidates, key=lambda r: r.valid_from or date.min)

    @staticmethod
    def _applies(reference: LegalReference, name: str, as_of: date) -> bool:
        return (
            reference.kind == VALUE_KIND
            and reference.name == name
            and reference.valid_from is not None
            and reference.valid_from <= as_of
            and (reference.valid_to is None or as_of <= reference.valid_to)
        )
