"""Chatbot ancré (M19) : réponse sur un document ou sur le droit, jamais hors contexte."""

import json
import logging
from collections.abc import Sequence
from typing import Protocol

from etics.application.chat import (
    DISCLAIMER,
    UNRELIABLE_ANSWER,
    ChatAnswer,
    ChatPlan,
    ContextChunk,
    chat_json_schema,
    parse_answer,
)
from etics.application.dto import ChatMessage, VectorHit
from etics.application.ports.embedder import Embedder
from etics.application.ports.llm_client import LLMClient
from etics.application.ports.prompt_provider import PromptProvider
from etics.application.read_models import ClauseWithAssessments, DocumentDetail

CHAT_PROMPT = "chat_v1"
CHARS_PER_TOKEN = 4
REPAIR_INSTRUCTION = (
    "Ta réponse est invalide : chaque citation doit désigner un élément du contexte fourni, "
    "avec exactement le même « kind » et le même « id ». Corrige-la et renvoie uniquement le "
    "JSON complet."
)
logger = logging.getLogger(__name__)


class LegalSearch(Protocol):
    def execute(self, query: str, *, limit: int = 5) -> list[VectorHit]: ...


class DocumentReader(Protocol):
    def get_document(self, document_id: int) -> DocumentDetail: ...

    def get_clauses(self, document_id: int, source: str | None) -> list[ClauseWithAssessments]: ...


class AskQuestion:
    """Contexte = clauses/champs d'un document, ou articles de loi ; jamais `label_dataset`."""

    def __init__(
        self,
        *,
        llm: LLMClient,
        embedder: Embedder,
        legal_search: LegalSearch,
        documents: DocumentReader,
        prompts: PromptProvider,
        max_context_chunks: int = 8,
        min_retrieval_score: float = 0.0,
        max_history_turns: int = 6,
    ) -> None:
        self._llm = llm
        self._embedder = embedder
        self._legal_search = legal_search
        self._documents = documents
        self._prompt = prompts.load(CHAT_PROMPT)
        self._schema = chat_json_schema()
        self._max_chunks = max_context_chunks
        self._min_score = min_retrieval_score
        self._max_history = max_history_turns

    def plan(self, question: str, *, document_id: int | None) -> ChatPlan:
        """Simulation : contexte assemblé, mais aucun appel au LLM."""
        context = self._context(question, document_id)
        messages = self._messages(question, context, ())
        schema_chars = len(json.dumps(self._schema))
        chars = sum(len(m.content) for m in messages) + schema_chars
        cached = bool(context) and self._llm.is_cached(messages, self._schema)
        return ChatPlan(
            model_id=self._llm.model_id,
            nb_calls=1 if context else 0,
            nb_cached=int(cached),
            estimated_prompt_tokens=chars // CHARS_PER_TOKEN,
        )

    def execute(
        self,
        question: str,
        *,
        document_id: int | None,
        history: Sequence[ChatMessage] = (),
    ) -> ChatAnswer:
        context = self._context(question, document_id)
        if not context:
            return ChatAnswer(False, UNRELIABLE_ANSWER)
        messages = self._messages(question, context, history)
        answer = self._ask(messages, context)
        if answer is None:
            return ChatAnswer(False, UNRELIABLE_ANSWER)
        if answer.answerable:
            return ChatAnswer(True, f"{answer.answer}\n\n{DISCLAIMER}", answer.citations)
        return answer

    def _ask(
        self, messages: list[ChatMessage], context: Sequence[ContextChunk]
    ) -> ChatAnswer | None:
        raw = self._llm.generate_structured(messages, self._schema)
        answer = parse_answer(raw, context)
        if answer is not None:
            return answer
        logger.warning("Réponse de chat invalide, une réparation est tentée.")
        repair = [
            *messages,
            ChatMessage("assistant", json.dumps(raw, ensure_ascii=False)),
            ChatMessage("user", REPAIR_INSTRUCTION),
        ]
        return parse_answer(self._llm.generate_structured(repair, self._schema), context)

    def _messages(
        self, question: str, context: Sequence[ContextChunk], history: Sequence[ChatMessage]
    ) -> list[ChatMessage]:
        context_text = "\n\n".join(f"[{c.kind}:{c.id}] {c.text}" for c in context)
        turns = list(history[-self._max_history :])
        return [
            ChatMessage("system", self._prompt.text),
            ChatMessage("system", f"## Contexte\n{context_text}"),
            *turns,
            ChatMessage("user", question),
        ]

    def _context(self, question: str, document_id: int | None) -> list[ContextChunk]:
        if document_id is not None:
            return self._document_context(question, document_id)
        return self._legal_context(question)

    def _legal_context(self, question: str) -> list[ContextChunk]:
        hits = self._legal_search.execute(question, limit=self._max_chunks)
        return [
            ContextChunk("article", str(hit.metadata.get("number", hit.item_id)), hit.text)
            for hit in hits
            if hit.score >= self._min_score
        ]

    def _document_context(self, question: str, document_id: int) -> list[ContextChunk]:
        detail = self._documents.get_document(document_id)
        clauses = self._documents.get_clauses(document_id, None)
        return [*self._field_chunks(detail), *self._clause_chunks(question, clauses)]

    @staticmethod
    def _field_chunks(detail: DocumentDetail) -> list[ContextChunk]:
        """Jamais `label_dataset` : donnée d'évaluation, pas une information du contrat."""
        if not detail.contract:
            return []
        fields = {k: v for k, v in detail.contract.items() if k != "details" and v is not None}
        if not fields:
            return []
        text = "; ".join(f"{key}={value}" for key, value in sorted(fields.items()))
        return [ContextChunk("field", "contrat", text)]

    def _clause_chunks(
        self, question: str, clauses: Sequence[ClauseWithAssessments]
    ) -> list[ContextChunk]:
        if not clauses:
            return []
        query = self._embedder.embed_query(question)
        embeddings = self._embedder.embed_passages([c.clause.text for c in clauses])
        scored = sorted(
            zip(clauses, embeddings, strict=True),
            key=lambda pair: sum(a * b for a, b in zip(query, pair[1], strict=True)),
            reverse=True,
        )
        kept = [pair[0] for pair in scored[: self._max_chunks]]
        return [self._clause_chunk(item) for item in kept]

    @staticmethod
    def _clause_chunk(item: ClauseWithAssessments) -> ContextChunk:
        text = item.clause.text
        detections = [a for a in item.assessments if a.source != "annotation"]
        if detections:
            parts = (f"{a.toxicity_type} {a.level}% ({a.justification})" for a in detections)
            text = f"{text}\n(Détection : {'; '.join(parts)})"
        return ContextChunk("clause", str(item.clause.clause_id), text)
