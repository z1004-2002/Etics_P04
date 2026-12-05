"""Port d'anonymisation."""

from typing import Protocol

from etics.application.dto import AnonymizedText


class Anonymizer(Protocol):
    def anonymize(self, text: str) -> AnonymizedText:
        """Masque les données personnelles ; seul producteur d'`AnonymizedText`."""
        ...
