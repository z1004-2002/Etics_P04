"""Inventaire des fichiers de contrat d'un dossier."""

from pathlib import Path

SUPPORTED_SUFFIXES = (".pdf", ".docx", ".txt")


class FileSystemInventory:
    """Fichiers PDF, DOCX et TXT du dossier, récursivement, triés ; éléments cachés ignorés."""

    def list_documents(self, folder: Path) -> list[Path]:
        return sorted(
            path
            for path in folder.rglob("*")
            if path.is_file()
            and path.suffix.lower() in SUPPORTED_SUFFIXES
            and not any(part.startswith(".") for part in path.relative_to(folder).parts)
        )
