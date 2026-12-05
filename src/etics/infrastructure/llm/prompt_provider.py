"""Chargement des prompts versionnés depuis le dossier `prompts/`."""

from pathlib import Path

from etics.application.dto import PromptTemplate
from etics.application.errors import ExtractionRejectedError


class FilePromptProvider:
    """`load("extraction_v1")` lit `prompts/extraction_v1.md` ; la version est le nom du fichier."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def load(self, name: str) -> PromptTemplate:
        path = self._directory / f"{name}.md"
        if not path.is_file():
            raise ExtractionRejectedError(f"Prompt introuvable : {path}")
        return PromptTemplate(version=name, text=path.read_text(encoding="utf-8").strip())
