"""Anonymiseur à expressions régulières.

Limites connues : adresses postales, dates de naissance et noms sans civilité ne sont pas
détectés ; les noms connus se passent au constructeur (`known_names`).
"""

import re
from collections.abc import Sequence

from etics.application.dto import AnonymizedText

_NAME_WORD = r"[A-ZÀ-ÖØ-Þ][\wÀ-ÿ'\u2019-]+"
_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[EMAIL]"),
    (re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b"), "[IBAN]"),
    (re.compile(r"\b[12](?:[ .]?\d{2}){3}[ .]?\d{3}[ .]?\d{3}(?:[ .]?\d{2})?\b"), "[NUM_SECU]"),
    (re.compile(r"(?<!\d)(?:(?:\+|00)33[ .]?|0)[1-9](?:[ .-]?\d{2}){4}(?!\d)"), "[TEL]"),
)
_CIVILITY_NAME = re.compile(
    rf"\b(M\.|Mme|Mlle|Monsieur|Madame|Mademoiselle)\s+{_NAME_WORD}(?:\s+{_NAME_WORD}){{0,2}}"
)


class RegexAnonymizer:
    """Masque e-mails, téléphones, IBAN, numéros de sécurité sociale et noms signalés."""

    def __init__(self, known_names: Sequence[str] = ()) -> None:
        names = sorted((n for n in known_names if n.strip()), key=len, reverse=True)
        pattern = "|".join(re.escape(name) for name in names)
        self._known_names = re.compile(rf"\b(?:{pattern})\b", re.IGNORECASE) if names else None

    def anonymize(self, text: str) -> AnonymizedText:
        for pattern, tag in _RULES:
            text = pattern.sub(tag, text)
        text = _CIVILITY_NAME.sub(r"\1 [NOM]", text)
        if self._known_names is not None:
            text = self._known_names.sub("[NOM]", text)
        return AnonymizedText(text)
