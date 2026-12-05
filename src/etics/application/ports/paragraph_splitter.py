"""Port de découpe en paragraphes numérotés."""

from typing import Protocol

from etics.application.dto import AnonymizedText, Paragraph


class ParagraphSplitter(Protocol):
    def split(self, text: AnonymizedText) -> tuple[Paragraph, ...]:
        """Paragraphes numérotés `P1`, `P2`, …"""
        ...
