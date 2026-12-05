"""Découpe d'un long document en morceaux de paragraphes avec recouvrement."""

from collections.abc import Sequence

from etics.application.dto import Paragraph


def split_into_chunks(
    paragraphs: Sequence[Paragraph], max_chars: int, overlap: int
) -> list[tuple[Paragraph, ...]]:
    """Morceaux d'au plus `max_chars` caractères (un paragraphe seul peut les dépasser).

    Chaque morceau reprend les `overlap` derniers paragraphes du précédent.
    """
    chunks: list[tuple[Paragraph, ...]] = []
    start = 0
    while start < len(paragraphs):
        end, size = start, 0
        while end < len(paragraphs):
            length = len(paragraphs[end].text)
            if end > start and size + length > max_chars:
                break
            size += length
            end += 1
        chunks.append(tuple(paragraphs[start:end]))
        if end >= len(paragraphs):
            break
        start = max(end - overlap, start + 1)
    return chunks
