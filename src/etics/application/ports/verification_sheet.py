"""Port de la feuille de vérification manuelle (fichier que l'équipe complète)."""

from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

from etics.application.extraction_verification import VerificationRow


class VerificationSheet(Protocol):
    def write(self, rows: Sequence[VerificationRow], path: Path, *, overwrite: bool) -> None:
        """Refuse d'écraser un fichier existant (il peut contenir des vérifications)."""
        ...

    def read(self, path: Path) -> list[VerificationRow]: ...
