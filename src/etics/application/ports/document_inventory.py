"""Port d'inventaire des fichiers d'un dossier."""

from pathlib import Path
from typing import Protocol


class DocumentInventory(Protocol):
    def list_documents(self, folder: Path) -> list[Path]:
        """Fichiers de contrat du dossier (récursif), triés."""
        ...
