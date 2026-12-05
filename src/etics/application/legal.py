"""Articles de loi analysés et port du parseur (M7)."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Protocol

from etics.application.dto import ExtractedText


@dataclass(frozen=True)
class ParsedArticle:
    """Article repéré dans un PDF ; `text` est le texte du document, jamais réécrit."""

    number: str
    text: str
    hierarchy: tuple[str, ...] = ()
    version: date | None = None


@dataclass(frozen=True)
class ParseReport:
    """Analyse d'un PDF : articles trouvés et anomalies (rien n'est ignoré en silence)."""

    articles: tuple[ParsedArticle, ...]
    pages_without_article: tuple[int, ...] = ()
    empty_articles: tuple[str, ...] = ()
    duplicate_articles: tuple[str, ...] = ()


class LegalArticleParser(Protocol):
    def parse(self, extracted: ExtractedText, *, default_version: date | None) -> ParseReport: ...


@dataclass(frozen=True)
class LegalFileReport:
    path: Path
    parse: ParseReport | None = None
    error: str | None = None


@dataclass(frozen=True)
class LegalLoadReport:
    files: tuple[LegalFileReport, ...]
    inserted: int = 0
    indexed: int = 0
