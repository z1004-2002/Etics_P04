"""Relecture manuelle facultative : clauses signalées exportées, corrections réimportées."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FlaggedClause:
    """Clause signalée par une méthode ; l'étiquette de dossier n'est volontairement pas incluse."""

    clause_id: int
    document_id: int
    text: str
    source: str
    toxicity_type: str
    level: int
    justification: str


@dataclass(frozen=True)
class ReviewDecision:
    """Ligne brute de la feuille relue, validée à l'import ; sans relecture, elle est ignorée."""

    line: int
    clause_id: str
    toxicity_type: str
    level: str
    comment: str
    annotator: str


@dataclass(frozen=True)
class ReviewImportReport:
    imported: int
    skipped: int
    errors: tuple[str, ...]
