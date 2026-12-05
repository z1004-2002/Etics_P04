"""Ports de la relecture : clauses signalées (lecture) et feuille CSV échangée avec l'équipe."""

from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

from etics.application.review_sample import FlaggedClause, ReviewDecision


class ReviewQueries(Protocol):
    def flagged_clauses(self) -> list[FlaggedClause]:
        """Clauses signalées (non saines) par une méthode, pas encore relues, une ligne chacune."""
        ...


class ReviewSheet(Protocol):
    def write(self, clauses: Sequence[FlaggedClause], path: Path, *, overwrite: bool) -> None: ...

    def read(self, path: Path) -> list[ReviewDecision]: ...
