"""Bibliothèque few-shot (≤ 12 exemples synthétiques équilibrés) et contrôle de fuite."""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from etics.application.dto import FewshotExample
from etics.application.errors import ConfigurationError
from etics.domain.value_objects import ToxicityType

MAX_EXAMPLES = 12
_WORD = re.compile(r"\w+")


@dataclass(frozen=True)
class FewshotLibrary:
    """Exemples rédigés par l'équipe : jamais tirés d'un document `dev` ou `test`."""

    examples: tuple[FewshotExample, ...]

    def __post_init__(self) -> None:
        if len(self.examples) > MAX_EXAMPLES:
            raise ConfigurationError(
                f"Bibliothèque few-shot trop grande : {len(self.examples)} > {MAX_EXAMPLES}."
            )
        healthy = sum(e.toxicity_type is ToxicityType.HEALTHY for e in self.examples)
        if healthy * 2 != len(self.examples):
            raise ConfigurationError(
                f"Bibliothèque few-shot déséquilibrée : {healthy} saine(s) sur "
                f"{len(self.examples)} exemple(s) (classes à égalité exigées)."
            )


def _tokens(text: str) -> frozenset[str]:
    return frozenset(_WORD.findall(text.lower()))


def _similarity(a: frozenset[str], b: frozenset[str]) -> float:
    return len(a & b) / len(a | b) if a | b else 0.0


def find_leaks(
    library: FewshotLibrary, texts: Sequence[str], min_similarity: float
) -> list[FewshotExample]:
    """Exemples identiques ou quasi identiques (Jaccard sur les mots) à l'un des textes."""
    protected = [_tokens(text) for text in texts]
    return [
        example
        for example in library.examples
        if any(
            _similarity(_tokens(example.clause_text), tokens) >= min_similarity
            for tokens in protected
        )
    ]


def ensure_no_leak(library: FewshotLibrary, texts: Sequence[str], min_similarity: float) -> None:
    leaks = find_leaks(library, texts, min_similarity)
    if leaks:
        shown = "; ".join(example.clause_text[:60] for example in leaks)
        raise ConfigurationError(
            f"Fuite few-shot : {len(leaks)} exemple(s) proche(s) d'une clause dev/test : {shown}"
        )
