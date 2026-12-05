"""Ports du contrôle du jeu de données : documents, groupes, classifieur de référence."""

from collections.abc import Mapping, Sequence
from typing import Protocol

from etics.application.dataset import DatasetDocument, DocumentText, ShortcutScore


class DatasetRepository(Protocol):
    def list_documents(self) -> list[DatasetDocument]: ...

    def list_texts(self) -> list[DocumentText]: ...

    def assign_groups(self, groups: Mapping[int, str | None]) -> None:
        """Écrit `group_id` ; `None` retire un groupe obsolète."""
        ...


class ShortcutBaseline(Protocol):
    def evaluate(self, documents: Sequence[DatasetDocument], *, seed: int) -> ShortcutScore:
        """Prédit l'étiquette du dossier avec longueur, origine et type de contrat seulement."""
        ...
