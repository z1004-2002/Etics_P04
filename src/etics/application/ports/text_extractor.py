"""Port d'extraction de texte."""

from pathlib import Path
from typing import Protocol

from etics.application.dto import ExtractedText


class TextExtractor(Protocol):
    def extract(self, path: Path) -> ExtractedText:
        """Texte nettoyé du fichier et son SHA-256."""
        ...
