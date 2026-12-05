"""Nettoyage du texte extrait. Seules ces opérations modifient le texte :

1. suppression des lignes répétées en tête ou en pied de page (numéros de page compris) ;
2. recollage des mots coupés par un tiret en fin de ligne ;
3. normalisation des espaces ;
4. regroupement des lignes en paragraphes, séparés par une ligne vide.
"""

import re
from collections import Counter
from collections.abc import Sequence

EDGE_LINES = 3
MIN_PAGE_RATIO = 0.5

_DIGITS = re.compile(r"\d+")
_HYPHENATED = re.compile(r"(\w)-\n(?=[a-zà-ÿ])")
_SPACES = re.compile(r"[ \t\u00a0]+")
_BLOCK_START = re.compile(
    r"^(?:(?:article|chapitre|titre|section|annexe)\b|\d+(?:\.\d+)*[.)]\s|[IVXLC]+[.)]\s"
    r"|[a-z][.)]\s|[-\u2022\u2013\u00b7]\s)",
    re.IGNORECASE,
)
_HEADING = re.compile(r"^(?:article|chapitre|titre|section|annexe)\b", re.IGNORECASE)
_SENTENCE_END = (".", ":", ";", "!", "?")
_MAX_HEADING_LENGTH = 80


def clean_pages(pages: Sequence[str]) -> str:
    """Texte nettoyé de toutes les pages, en paragraphes séparés par une ligne vide."""
    repeated = _repeated_edge_lines(pages)
    kept = [line for page in pages for line in _page_lines(page, repeated)]
    text = _HYPHENATED.sub(r"\1", "\n".join(kept))
    return "\n\n".join(_paragraphs(text.split("\n")))


def _normalize(line: str) -> str:
    return _DIGITS.sub("#", _SPACES.sub(" ", line.strip())).lower()


def _edge_lines(page: str) -> set[str]:
    lines = [_normalize(line) for line in page.splitlines() if line.strip()]
    return {*lines[:EDGE_LINES], *lines[-EDGE_LINES:]}


def _repeated_edge_lines(pages: Sequence[str]) -> set[str]:
    """Lignes de bord présentes sur au moins la moitié des pages (et sur 2 pages minimum)."""
    if len(pages) < 2:
        return set()
    counts = Counter(line for page in pages for line in _edge_lines(page))
    return {line for line, n in counts.items() if n >= 2 and n / len(pages) >= MIN_PAGE_RATIO}


def _page_lines(page: str, repeated: set[str]) -> list[str]:
    lines = [_SPACES.sub(" ", line).strip() for line in page.splitlines()]
    edges = {i for i, line in enumerate(lines) if line}
    first, last = sorted(edges)[:EDGE_LINES], sorted(edges)[-EDGE_LINES:]
    border = {*first, *last}
    # Un intitulé « Article N » ne diffère d'une page à l'autre que par ses chiffres : il ne doit
    # jamais être pris pour un en-tête répété.
    return [
        line
        for i, line in enumerate(lines)
        if _HEADING.match(line) or not (i in border and _normalize(line) in repeated)
    ]


def _starts_new_paragraph(previous: str, line: str) -> bool:
    if _BLOCK_START.match(line):
        return True
    if previous.isupper() and len(previous) < _MAX_HEADING_LENGTH:
        return True
    if _HEADING.match(previous) and len(previous) < _MAX_HEADING_LENGTH and line[:1].isupper():
        return True
    return previous.endswith(_SENTENCE_END) and line[:1].isupper()


def _paragraphs(lines: Sequence[str]) -> list[str]:
    paragraphs: list[str] = []
    current = ""
    for line in lines:
        if not line:
            if current:
                paragraphs.append(current)
                current = ""
        elif current and not _starts_new_paragraph(current, line):
            current = f"{current} {line}"
        else:
            if current:
                paragraphs.append(current)
            current = line
    if current:
        paragraphs.append(current)
    return paragraphs
