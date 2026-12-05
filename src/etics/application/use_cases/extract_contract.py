"""Extraction pilotée par le LLM : il regroupe et type, le code valide, reconstruit, calcule."""

import json
import logging
from collections.abc import Sequence
from typing import Any

from etics.application.chunking import split_into_chunks
from etics.application.contract_builder import build_contract
from etics.application.dto import (
    AnonymizedDocument,
    ChatMessage,
    ContractExtraction,
    ExtractionPlan,
    Paragraph,
)
from etics.application.errors import ExtractionRejectedError
from etics.application.extraction_schema import (
    ClauseGrouping,
    ContractFields,
    Evidence,
    extraction_json_schema,
)
from etics.application.extraction_validation import ValidationOutcome, validate_extraction
from etics.application.ports.clock import Clock
from etics.application.ports.llm_client import LLMClient
from etics.application.ports.prompt_provider import PromptProvider
from etics.domain.entities import Clause

logger = logging.getLogger(__name__)

EXTRACTION_PROMPT = "extraction_v1"
CHARS_PER_TOKEN = 4
MAX_PROBLEMS_SHOWN = 5
PARAGRAPH_SEPARATOR = "\n\n"
REPAIR_INSTRUCTION = (
    "Ta réponse est invalide pour les raisons suivantes :\n{problems}\n"
    "Corrige-la et renvoie uniquement le JSON complet, conforme au schéma. "
    "Chaque citation doit être copiée mot pour mot depuis les paragraphes fournis."
)


class ExtractContract:
    """Implémente `ContractExtractor` ; un appel par morceau (un seul pour un contrat court)."""

    def __init__(
        self,
        *,
        llm: LLMClient,
        prompts: PromptProvider,
        clock: Clock,
        max_chunk_chars: int = 12_000,
        chunk_overlap: int = 3,
    ) -> None:
        self._llm = llm
        self._prompt = prompts.load(EXTRACTION_PROMPT)
        self._clock = clock
        self._max_chunk_chars = max_chunk_chars
        self._chunk_overlap = chunk_overlap
        self._schema: dict[str, Any] = extraction_json_schema()

    def plan(self, document: AnonymizedDocument) -> ExtractionPlan:
        """Simulation : nombre d'appels, appels en cache, jetons d'entrée estimés (sans appel)."""
        chunks = self._chunks(document)
        messages = [self._messages(chunk) for chunk in chunks]
        schema_chars = len(json.dumps(self._schema))
        chars = sum(len(m.content) for ms in messages for m in ms) + schema_chars * len(messages)
        return ExtractionPlan(
            model_id=self._llm.model_id,
            nb_calls=len(chunks),
            nb_cached=sum(self._llm.is_cached(ms, self._schema) for ms in messages),
            estimated_prompt_tokens=chars // CHARS_PER_TOKEN,
        )

    def extract_from(self, document: AnonymizedDocument) -> ContractExtraction:
        chunks = self._chunks(document)
        outcomes = [self._extract_chunk(chunk) for chunk in chunks]
        clauses = self._merge_clauses(outcomes)
        fields, citations = self._merge_fields(outcomes)
        details = {
            "model_id": self._llm.model_id,
            "prompt_version": self._prompt.version,
            "extracted_at": self._clock.now().isoformat(),
            "nb_chunks": len(chunks),
            "uncovered_paragraphs": self._uncovered(document, clauses),
        }
        built = build_contract(fields, citations, details)
        return ContractExtraction(
            clauses=self._rebuild_clauses(document, clauses, details),
            contract=built.contract,
            contract_type=built.contract_type,
            details=details,
        )

    def _chunks(self, document: AnonymizedDocument) -> list[tuple[Paragraph, ...]]:
        return split_into_chunks(document.paragraphs, self._max_chunk_chars, self._chunk_overlap)

    def _messages(self, chunk: Sequence[Paragraph]) -> list[ChatMessage]:
        body = "\n".join(f"[{p.paragraph_id}] {p.text}" for p in chunk)
        return [ChatMessage("system", self._prompt.text), ChatMessage("user", body)]

    def _extract_chunk(self, chunk: Sequence[Paragraph]) -> ValidationOutcome:
        messages = self._messages(chunk)
        raw = self._llm.generate_structured(messages, self._schema)
        outcome = validate_extraction(raw, chunk)
        if outcome.response is not None:
            return outcome
        logger.warning("Réponse invalide, une réparation est tentée : %s", outcome.problems)
        repair = [
            *messages,
            ChatMessage("assistant", json.dumps(raw, ensure_ascii=False)),
            ChatMessage("user", REPAIR_INSTRUCTION.format(problems=_bullets(outcome.problems))),
        ]
        outcome = validate_extraction(self._llm.generate_structured(repair, self._schema), chunk)
        if outcome.response is None:
            shown = "; ".join(outcome.problems[:MAX_PROBLEMS_SHOWN])
            raise ExtractionRejectedError(f"Extraction rejetée après réparation : {shown}")
        return outcome

    @staticmethod
    def _merge_clauses(outcomes: Sequence[ValidationOutcome]) -> list[ClauseGrouping]:
        """Le recouvrement entre morceaux peut dupliquer une clause : la première l'emporte."""
        merged: list[ClauseGrouping] = []
        used: set[str] = set()
        for outcome in outcomes:
            assert outcome.response is not None
            for clause in outcome.response.clauses:
                if used.isdisjoint(clause.paragraph_ids):
                    merged.append(clause)
                    used.update(clause.paragraph_ids)
        return merged

    @staticmethod
    def _merge_fields(
        outcomes: Sequence[ValidationOutcome],
    ) -> tuple[ContractFields, dict[str, str | None]]:
        """Pour chaque champ, la première valeur non nulle (morceau le plus précoce) l'emporte."""
        values: dict[str, Evidence] = {}
        citations: dict[str, str | None] = {}
        for outcome in outcomes:
            assert outcome.response is not None
            for name in ContractFields.model_fields:
                evidence = getattr(outcome.response.fields, name)
                if evidence is not None and name not in values:
                    values[name] = evidence
                    citations[name] = outcome.citations.get(name)
        merged = ContractFields.model_validate({n: v.model_dump() for n, v in values.items()})
        return merged, citations

    @staticmethod
    def _rebuild_clauses(
        document: AnonymizedDocument, groupings: Sequence[ClauseGrouping], details: dict[str, Any]
    ) -> tuple[Clause, ...]:
        """Le texte d'une clause est la concaténation des paragraphes d'origine, jamais du LLM."""
        order = {p.paragraph_id: i for i, p in enumerate(document.paragraphs)}
        text_by_id = {p.paragraph_id: p.text for p in document.paragraphs}
        ordered = sorted(groupings, key=lambda g: min(order[i] for i in g.paragraph_ids))
        clauses: list[Clause] = []
        for position, grouping in enumerate(ordered, start=1):
            ids = sorted(grouping.paragraph_ids, key=order.__getitem__)
            clauses.append(
                Clause(
                    position=position,
                    text=PARAGRAPH_SEPARATOR.join(text_by_id[i] for i in ids),
                    title=grouping.title,
                    clause_type=grouping.clause_type,
                    details={
                        "paragraph_ids": ids,
                        "model_id": details["model_id"],
                        "prompt_version": details["prompt_version"],
                        "extracted_at": details["extracted_at"],
                    },
                )
            )
        return tuple(clauses)

    @staticmethod
    def _uncovered(document: AnonymizedDocument, groupings: Sequence[ClauseGrouping]) -> list[str]:
        used = {i for g in groupings for i in g.paragraph_ids}
        return [p.paragraph_id for p in document.paragraphs if p.paragraph_id not in used]


def _bullets(problems: Sequence[str]) -> str:
    return "\n".join(f"- {problem}" for problem in problems)
