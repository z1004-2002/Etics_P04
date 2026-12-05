"""Validation par le code de la réponse du LLM : schéma, paragraphes, citations, plausibilité."""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any

from pydantic import BaseModel, ValidationError

from etics.application.dto import Paragraph
from etics.application.extraction_schema import Evidence, ExtractionResponse, TextEvidence

# Bornes physiques ou arithmétiques, jamais des seuils légaux.
MAX_WEEKLY_HOURS = 168
MAX_PERCENT = 100
MAX_SCHEMA_PROBLEMS = 10

_WHITESPACE = re.compile(r"\s+")
_DATE_FIELDS = ("start_date", "end_date")
_NON_NEGATIVE_FIELDS = (
    "paid_leave_days",
    "salary_amount",
    "salary_amount_max",
    "variable_pay_pct",
    "trial_period",
    "notice",
)


@dataclass(frozen=True)
class ValidationOutcome:
    """Réponse validée, ou liste de problèmes exploitables pour la réparation."""

    response: ExtractionResponse | None
    problems: tuple[str, ...]
    citations: Mapping[str, str | None]  # champ -> id du paragraphe contenant la citation


def normalize_whitespace(text: str) -> str:
    return _WHITESPACE.sub(" ", text).strip()


def validate_extraction(raw: dict[str, Any], paragraphs: Sequence[Paragraph]) -> ValidationOutcome:
    try:
        response = ExtractionResponse.model_validate(raw)
    except ValidationError as error:
        schema_problems = tuple(
            f"schéma : {'.'.join(map(str, e['loc']))} : {e['msg']}" for e in error.errors()
        )
        return ValidationOutcome(None, schema_problems[:MAX_SCHEMA_PROBLEMS], {})
    problems = _clause_problems(response, paragraphs)
    citations, quote_problems = _check_quotes(response, paragraphs)
    problems += quote_problems + _plausibility_problems(response)
    return ValidationOutcome(None if problems else response, tuple(problems), citations)


def _clause_problems(response: ExtractionResponse, paragraphs: Sequence[Paragraph]) -> list[str]:
    known = {p.paragraph_id for p in paragraphs}
    seen: set[str] = set()
    problems: list[str] = []
    if not response.clauses:
        problems.append("aucune clause renvoyée")
    for clause in response.clauses:
        for paragraph_id in clause.paragraph_ids:
            if paragraph_id not in known:
                problems.append(f"paragraphe inconnu : {paragraph_id}")
            elif paragraph_id in seen:
                problems.append(f"paragraphe utilisé dans deux clauses : {paragraph_id}")
            seen.add(paragraph_id)
    return problems


def _evidences(model: BaseModel) -> dict[str, Evidence]:
    found = {name: getattr(model, name) for name in type(model).model_fields}
    return {name: value for name, value in found.items() if isinstance(value, Evidence)}


def _check_quotes(
    response: ExtractionResponse, paragraphs: Sequence[Paragraph]
) -> tuple[dict[str, str | None], list[str]]:
    normalized = [(p.paragraph_id, normalize_whitespace(p.text)) for p in paragraphs]
    full_text = " ".join(text for _, text in normalized)
    citations: dict[str, str | None] = {}
    problems: list[str] = []
    for name, evidence in _evidences(response.fields).items():
        quote = normalize_whitespace(evidence.quote)
        owner = next((pid for pid, text in normalized if quote and quote in text), None)
        if owner is None and not (quote and quote in full_text):
            problems.append(f"citation introuvable pour {name} : « {evidence.quote} »")
            continue
        citations[name] = owner
    return citations, problems


def _plausibility_problems(response: ExtractionResponse) -> list[str]:
    fields = response.fields
    problems = [f"date invalide pour {n}" for n in _DATE_FIELDS if _bad_date(getattr(fields, n))]
    for name in _NON_NEGATIVE_FIELDS:
        evidence = getattr(fields, name)
        if evidence is not None and evidence.value < 0:
            problems.append(f"valeur négative pour {name}")
    hours = fields.weekly_hours
    if hours is not None and not 0 < hours.value <= MAX_WEEKLY_HOURS:
        problems.append(f"durée hebdomadaire invraisemblable : {hours.value}")
    percent = fields.variable_pay_pct
    if percent is not None and not 0 <= percent.value <= MAX_PERCENT:
        problems.append(f"pourcentage hors 0-100 : {percent.value}")
    months = fields.salary_months_in_year
    if months is not None and (months.value < 1 or months.value != int(months.value)):
        problems.append(f"nombre de mois invalide : {months.value}")
    problems.extend(_date_order_problems(fields.start_date, fields.end_date))
    return problems


def _bad_date(evidence: TextEvidence | None) -> bool:
    if evidence is None:
        return False
    try:
        date.fromisoformat(evidence.value)
    except ValueError:
        return True
    return False


def _date_order_problems(start: TextEvidence | None, end: TextEvidence | None) -> list[str]:
    if start is None or end is None or _bad_date(start) or _bad_date(end):
        return []
    if date.fromisoformat(end.value) < date.fromisoformat(start.value):
        return ["la date de fin précède la date de début"]
    return []
