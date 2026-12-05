import logging

import etics
from etics.logging_config import configure_logging


def test_package_exposes_version() -> None:
    assert etics.__version__ == "0.1.0"


def test_configure_logging_sets_root_level() -> None:
    configure_logging("DEBUG")

    assert logging.getLogger().level == logging.DEBUG
