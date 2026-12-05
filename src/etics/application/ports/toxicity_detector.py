"""Ports de détection : clause (niveaux 1 et 3) et document (niveau 2)."""

from collections.abc import Sequence
from typing import Protocol

from etics.application.dto import ClauseDetection, DocumentScore
from etics.domain.entities import Clause


class ToxicityDetector(Protocol):
    source: str

    def detect(self, clause: Clause) -> ClauseDetection: ...


class DocumentClassifier(Protocol):
    def classify(self, clauses: Sequence[Clause]) -> DocumentScore: ...
