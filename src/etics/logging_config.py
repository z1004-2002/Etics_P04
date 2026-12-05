"""Configuration du module logging (seule sortie de diagnostic du projet)."""

import logging

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def configure_logging(level: str = "INFO") -> None:
    """Initialise le logging racine au niveau demandé (ex. « INFO »)."""
    logging.basicConfig(level=level.upper(), format=LOG_FORMAT, force=True)
