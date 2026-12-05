"""Chargement de l'entrepôt (schéma en étoile) depuis la base opérationnelle."""

from etics.application.evaluation import WarehouseReport
from etics.application.ports.evaluation_repository import WarehouseLoader


class LoadWarehouse:
    def __init__(self, *, loader: WarehouseLoader) -> None:
        self._loader = loader

    def execute(self) -> WarehouseReport:
        return self._loader.load()
