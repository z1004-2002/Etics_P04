"""Niveau 3 : détection par LLM, avec articles retrouvés (RAG) et exemples few-shot en option.

Le LLM classe une clause et cite des articles ; il n'écrit jamais le texte d'une clause. Un
article cité qui ne figure pas parmi ceux fournis fait rejeter la réponse.
"""

import json
import re
from collections.abc import Sequence
from typing import Any, Protocol

from etics.application.dto import (
    ChatMessage,
    ClauseDetection,
    DetectionPlan,
    FewshotExample,
    VectorHit,
)
from etics.application.errors import DetectionRejectedError
from etics.application.fewshot import FewshotLibrary, ensure_no_leak
from etics.application.ports.embedder import Embedder
from etics.application.ports.llm_client import LLMClient
from etics.application.ports.prompt_provider import PromptProvider
from etics.domain.entities import Clause, Contract
from etics.domain.value_objects import (
    MAX_LEVEL,
    MIN_LEVEL,
    AssessmentSource,
    ToxicityLevel,
    ToxicityType,
)

DETECTION_PROMPT = "detection_v1"
CHARS_PER_TOKEN = 4
MAX_ARTICLE_CHARS = 1500
_SOURCES = {
    (False, False): AssessmentSource.LLM_ZERO,
    (False, True): AssessmentSource.LLM_FEWSHOT,
    (True, False): AssessmentSource.LLM_RAG,
    (True, True): AssessmentSource.LLM_RAG_FEWSHOT,
}


class LegalRetriever(Protocol):
    """Recherche des articles du Code du travail (`SearchLegalReference`)."""

    def execute(self, query: str, *, limit: int = 5) -> list[VectorHit]: ...


def detection_json_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {
            "toxicity_type": {"type": "string", "enum": [t.value for t in ToxicityType]},
            "level": {"type": "integer", "minimum": MIN_LEVEL, "maximum": MAX_LEVEL},
            "justification": {"type": "string"},
            "cited_articles": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["toxicity_type", "level", "justification", "cited_articles"],
    }


def _normalize(number: str) -> str:
    return re.sub(r"[\s.]", "", number).upper()


class LlmRagFewshotDetector:
    """Implémente `ToxicityDetector` ; `use_rag` et `use_fewshot` donnent les 4 variantes."""

    def __init__(
        self,
        *,
        llm: LLMClient,
        prompts: PromptProvider,
        embedder: Embedder,
        library: FewshotLibrary,
        retriever: LegalRetriever | None = None,
        use_rag: bool = True,
        use_fewshot: bool = True,
        rag_limit: int = 3,
        fewshot_k: int = 4,
        protected_texts: Sequence[str] = (),
        leak_similarity: float = 1.0,
    ) -> None:
        """`protected_texts` : clauses dev/test, dont aucun exemple ne doit être proche."""
        if use_rag and retriever is None:
            raise ValueError("`use_rag` exige un retriever.")
        if use_fewshot:
            ensure_no_leak(library, protected_texts, leak_similarity)
        self._llm = llm
        self._prompt = prompts.load(DETECTION_PROMPT)
        self._embedder = embedder
        self._library = library
        self._retriever = retriever
        self._use_rag = use_rag
        self._use_fewshot = use_fewshot
        self._rag_limit = rag_limit
        self._fewshot_k = fewshot_k
        self._schema = detection_json_schema()
        self._library_embeddings: list[tuple[float, ...]] | None = None
        self.source = _SOURCES[(use_rag, use_fewshot)]
        self.model = llm.model_id
        self.prompt_version = self._prompt.version

    def detect(self, clause: Clause, *, contract: Contract | None = None) -> ClauseDetection:
        messages, articles = self._messages(clause)
        raw = self._llm.generate_structured(messages, self._schema)
        return self._parse(raw, articles)

    def plan(self, clauses: Sequence[Clause]) -> DetectionPlan:
        """Simulation : appels, appels en cache et jetons d'entrée estimés, sans appel au LLM."""
        batches = [self._messages(clause)[0] for clause in clauses]
        schema_chars = len(json.dumps(self._schema))
        chars = sum(len(m.content) for ms in batches for m in ms) + schema_chars * len(batches)
        return DetectionPlan(
            model_id=self.model,
            nb_calls=len(batches),
            nb_cached=sum(self._llm.is_cached(ms, self._schema) for ms in batches),
            estimated_prompt_tokens=chars // CHARS_PER_TOKEN,
        )

    def _messages(self, clause: Clause) -> tuple[list[ChatMessage], dict[str, str]]:
        sections: list[str] = []
        articles: dict[str, str] = {}
        if self._use_fewshot:
            sections.append(self._fewshot_section(clause))
        if self._use_rag:
            articles = self._retrieve(clause)
            sections.append(_articles_section(articles))
        sections.append(f"## Clause à analyser\n{clause.text}")
        messages = [
            ChatMessage("system", self._prompt.text),
            ChatMessage("user", "\n\n".join(sections)),
        ]
        return messages, articles

    def _retrieve(self, clause: Clause) -> dict[str, str]:
        assert self._retriever is not None
        hits = self._retriever.execute(clause.text, limit=self._rag_limit)
        return {str(hit.metadata.get("number", hit.item_id)): hit.text for hit in hits}

    def _fewshot_section(self, clause: Clause) -> str:
        chosen = self._closest_examples(clause)
        lines = ["## Exemples (synthétiques) de clauses déjà classées"]
        for example in chosen:
            lines.append(
                f"Clause : {example.clause_text}\n"
                f"Réponse : toxicity_type={example.toxicity_type.value}, "
                f"level={example.level}, justification={example.justification}"
            )
        return "\n\n".join(lines)

    def _closest_examples(self, clause: Clause) -> list[FewshotExample]:
        examples = self._library.examples
        if self._library_embeddings is None:
            self._library_embeddings = self._embedder.embed_passages(
                [example.clause_text for example in examples]
            )
        query = self._embedder.embed_passages([clause.text])[0]
        scores = [
            sum(a * b for a, b in zip(query, e, strict=True)) for e in self._library_embeddings
        ]
        ranked = sorted(range(len(examples)), key=lambda i: scores[i], reverse=True)
        return [examples[i] for i in ranked[: self._fewshot_k]]

    def _parse(self, raw: dict[str, Any], articles: dict[str, str]) -> ClauseDetection:
        try:
            toxicity_type = ToxicityType(raw["toxicity_type"])
            level = raw["level"]
            justification = raw["justification"]
            cited = raw["cited_articles"]
        except (KeyError, ValueError) as error:
            raise DetectionRejectedError(f"Réponse du LLM invalide : {error!r}") from error
        valid_level = isinstance(level, int) and not isinstance(level, bool)
        if not valid_level or not MIN_LEVEL <= level <= MAX_LEVEL:
            raise DetectionRejectedError(f"Niveau de toxicité invalide : {level!r}")
        if not isinstance(justification, str) or not justification.strip():
            raise DetectionRejectedError("Justification absente.")
        if not isinstance(cited, list) or not all(isinstance(item, str) for item in cited):
            raise DetectionRejectedError("`cited_articles` doit être une liste de textes.")
        provided = {_normalize(number): number for number in articles}
        unknown = [item for item in cited if _normalize(item) not in provided]
        if unknown:
            if not articles:
                # Sans RAG, aucune référence n'est vérifiable : une citation invérifiable ne
                # peut pas fonder un verdict toxique, donc la clause retombe saine plutôt
                # que d'être rejetée.
                return ClauseDetection(
                    ToxicityType.HEALTHY,
                    ToxicityLevel(MIN_LEVEL),
                    "Citation d'article non vérifiable en l'absence de référentiel fourni ; "
                    "clause reclassée saine par défaut.",
                )
            raise DetectionRejectedError(f"Articles cités absents des articles fournis : {unknown}")
        return ClauseDetection(
            toxicity_type,
            ToxicityLevel(level),
            justification.strip(),
            tuple(provided[_normalize(item)] for item in cited),
        )


def _articles_section(articles: dict[str, str]) -> str:
    if not articles:
        return "## Articles du Code du travail fournis\n(aucun article retrouvé)"
    lines = [f"[{number}] {text[:MAX_ARTICLE_CHARS]}" for number, text in articles.items()]
    return "## Articles du Code du travail fournis\n" + "\n".join(lines)
