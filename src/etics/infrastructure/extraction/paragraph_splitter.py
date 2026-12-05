"""Découpe d'un texte en paragraphes numérotés."""

from etics.application.dto import AnonymizedText, Paragraph

PARAGRAPH_SEPARATOR = "\n\n"


class BlankLineParagraphSplitter:
    """Un paragraphe par bloc séparé d'une ligne vide : la jointure redonne le texte exact."""

    def split(self, text: AnonymizedText) -> tuple[Paragraph, ...]:
        blocks = [block for block in text.text.split(PARAGRAPH_SEPARATOR) if block]
        return tuple(Paragraph(f"P{i}", block) for i, block in enumerate(blocks, start=1))
