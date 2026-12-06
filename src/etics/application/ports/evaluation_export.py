"""Port d'export de l'évaluation (CSV, figure) sur le disque."""

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Protocol

from etics.domain.value_objects import Split


class EvaluationExport(Protocol):
    def write(
        self,
        split: Split,
        methods: Sequence[Mapping[str, str]],
        false_negatives: Sequence[Mapping[str, str]],
        flagged_in_non_toxic: Sequence[Mapping[str, str]],
        directory: Path,
    ) -> tuple[Path, ...]:
        """Écrit les fichiers dans `directory/<split>/` ; renvoie les chemins créés."""
        ...
