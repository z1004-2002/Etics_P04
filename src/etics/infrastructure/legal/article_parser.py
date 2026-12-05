"""Repère les articles du Code du travail dans le texte d'un PDF (expressions régulières)."""

import re
from dataclasses import dataclass, field
from datetime import date

from etics.application.dto import ExtractedText
from etics.application.legal import ParsedArticle, ParseReport

_NUMBER = r"(?P<letter>[LRD])\.?\s?(?P<digits>\d{4}-\d+(?:-\d+)*)"
# « Article L1221-1 … » (le mot « Article » lève toute ambiguïté) ou numéro isolé en début de bloc.
_ARTICLE_WORD = re.compile(rf"^Article\s+{_NUMBER}\b(?P<rest>.*)$", re.DOTALL | re.IGNORECASE)
_ARTICLE_BARE = re.compile(rf"^{_NUMBER}(?=\s*(?:[:.\-\u2013]|$))(?P<rest>.*)$", re.DOTALL)
_PAGE_HIT = re.compile(rf"^\s*(?:Article\s+)?{_NUMBER}\b", re.MULTILINE)
_HIERARCHY = re.compile(
    r"^(?P<level>Partie|Livre|Titre|Chapitre|Sous-section|Section)\b[^\n]{0,120}$",
    re.IGNORECASE,
)
_LEVELS = ("partie", "livre", "titre", "chapitre", "section", "sous-section")
_MONTH_NAMES = (
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
)
_MONTHS = {name: number for number, name in enumerate(_MONTH_NAMES, start=1)}
_IN_FORCE = re.compile(
    r"en vigueur\s+(?:depuis\s+le|au|le)\s+(?P<date>[^\n.]{6,30})", re.IGNORECASE
)
_WORD_DATE = re.compile(r"(?P<d>\d{1,2})(?:er)?\s+(?P<m>[a-zéûà]+)\s+(?P<y>\d{4})", re.IGNORECASE)
_NUMERIC_DATE = re.compile(r"(?P<d>\d{1,2})/(?P<m>\d{1,2})/(?P<y>\d{4})")
_ISO_DATE = re.compile(r"(?P<y>\d{4})-(?P<m>\d{2})-(?P<d>\d{2})")
_LEADING_SEPARATORS = " \t:.-\u2013"


def parse_french_date(text: str) -> date | None:
    """Date en toutes lettres (« 1er mai 2008 »), `jj/mm/aaaa` ou ISO ; `None` sinon."""
    for pattern in (_NUMERIC_DATE, _ISO_DATE):
        match = pattern.search(text)
        if match:
            return _safe_date(match["y"], match["m"], match["d"])
    match = _WORD_DATE.search(text)
    month = _MONTHS.get(match["m"].lower()) if match else None
    if match and month:
        return _safe_date(match["y"], str(month), match["d"])
    return None


def _safe_date(year: str, month: str, day: str) -> date | None:
    try:
        return date(int(year), int(month), int(day))
    except ValueError:
        return None


@dataclass
class _Draft:
    number: str
    hierarchy: tuple[str, ...]
    blocks: list[str]
    version: date | None = None

    @property
    def text(self) -> str:
        return "\n\n".join(block for block in self.blocks if block).strip()


@dataclass
class _State:
    drafts: list[_Draft] = field(default_factory=list)
    levels: dict[str, str] = field(default_factory=dict)
    document_version: date | None = None


class RegexLegalArticleParser:
    """Un article commence par son numéro ; son texte court jusqu'au suivant, sans réécriture."""

    def parse(self, extracted: ExtractedText, *, default_version: date | None) -> ParseReport:
        state = _State()
        for block in extracted.text.split("\n\n"):
            self._read_block(block.strip(), state)
        # Un en-tête répété (« version en vigueur au … ») est retiré du texte nettoyé : on le
        # cherche aussi dans les pages brutes.
        state.document_version = state.document_version or _first_version(extracted.pages)
        articles, empty, duplicates = self._finalize(state, default_version)
        return ParseReport(
            tuple(articles), self._pages_without_article(extracted), tuple(empty), tuple(duplicates)
        )

    def _read_block(self, block: str, state: _State) -> None:
        if not block:
            return
        header = _ARTICLE_WORD.match(block) or _ARTICLE_BARE.match(block)
        if header:
            number = f"{header['letter'].upper()}{header['digits']}"
            rest = header["rest"].lstrip(_LEADING_SEPARATORS).strip()
            hierarchy = tuple(state.levels[level] for level in _LEVELS if level in state.levels)
            state.drafts.append(_Draft(number, hierarchy, [rest]))
            return
        heading = _HIERARCHY.match(block)
        if heading and "\n" not in block:
            self._update_levels(state, heading["level"].lower(), block)
            return
        self._attach(block, state)

    @staticmethod
    def _update_levels(state: _State, level: str, text: str) -> None:
        index = _LEVELS.index(level)
        for deeper in _LEVELS[index:]:
            state.levels.pop(deeper, None)
        state.levels[level] = text

    @staticmethod
    def _attach(block: str, state: _State) -> None:
        version = _version_in(block)
        if not state.drafts:
            state.document_version = state.document_version or version
            return
        draft = state.drafts[-1]
        draft.version = draft.version or version
        draft.blocks.append(block)

    @staticmethod
    def _finalize(
        state: _State, default_version: date | None
    ) -> tuple[list[ParsedArticle], list[str], list[str]]:
        articles: list[ParsedArticle] = []
        empty: list[str] = []
        duplicates: list[str] = []
        seen: set[tuple[str, date | None]] = set()
        for draft in state.drafts:
            version = draft.version or state.document_version or default_version
            if not draft.text:
                empty.append(draft.number)
            elif (draft.number, version) in seen:
                duplicates.append(draft.number)
            else:
                seen.add((draft.number, version))
                articles.append(ParsedArticle(draft.number, draft.text, draft.hierarchy, version))
        return articles, empty, duplicates

    @staticmethod
    def _pages_without_article(extracted: ExtractedText) -> tuple[int, ...]:
        return tuple(
            number
            for number, page in enumerate(extracted.pages, start=1)
            if not _PAGE_HIT.search(page)
        )


def _version_in(block: str) -> date | None:
    match = _IN_FORCE.search(block)
    return parse_french_date(match["date"]) if match else None


def _first_version(pages: tuple[str, ...]) -> date | None:
    return next((v for page in pages if (v := _version_in(page))), None)
