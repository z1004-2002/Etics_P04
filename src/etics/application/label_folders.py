"""Étiquette de document déduite du nom du dossier parent (`LABEL_FOLDERS`)."""

from dataclasses import dataclass
from pathlib import Path

from etics.domain.errors import InvalidValueError
from etics.domain.value_objects import LabelDataset


@dataclass(frozen=True)
class LabelFolders:
    """Noms des dossiers : le premier désigne les contrats toxiques, le second les autres."""

    toxic: str
    non_toxic: str

    @classmethod
    def from_names(cls, names: list[str]) -> "LabelFolders":
        if len(names) != 2:
            raise InvalidValueError(f"LABEL_FOLDERS attend deux noms : {names}")
        return cls(toxic=names[0], non_toxic=names[1])

    def resolve(self, path: Path) -> LabelDataset | None:
        """`None` quand le dossier parent n'est pas l'un des deux dossiers connus."""
        folder = path.parent.name
        if folder == self.toxic:
            return LabelDataset.TOXIC
        if folder == self.non_toxic:
            return LabelDataset.NON_TOXIC
        return None
