"""Client Groq : sortie structurée, reprise sur 429, cache, limiteur et plafonds."""

import json
import logging
import time
from collections.abc import Callable, Sequence
from typing import Any, Literal

import groq

from etics.application.dto import ChatMessage
from etics.application.errors import (
    LLMBudgetExceededError,
    LLMResponseError,
    LLMUnavailableError,
)
from etics.infrastructure.llm.cache import DiskLlmCache, cache_key
from etics.infrastructure.llm.rate_limiter import TokenRateLimiter
from etics.infrastructure.llm.usage import LLMUsageTracker, TokenLog

logger = logging.getLogger(__name__)

CHARS_PER_TOKEN = 4
ESTIMATED_COMPLETION_TOKENS = 1500
MAX_BACKOFF_SECONDS = 60.0

StructuredMode = Literal["json_schema", "json_object"]
_VERBOSE_KEYS = ("title", "description")
# Erreurs de configuration (clé, modèle, permissions) : une reprise ne peut pas les résoudre.
_NON_RETRYABLE_ERRORS = (groq.AuthenticationError, groq.PermissionDeniedError, groq.NotFoundError)


class GroqLLMClient:
    """Implémente `LLMClient` (temperature=0, json_schema)."""

    def __init__(
        self,
        *,
        sdk_factory: Callable[[], Any],
        model_id: str,
        cache: DiskLlmCache,
        limiter: TokenRateLimiter,
        tracker: LLMUsageTracker,
        token_log: TokenLog,
        structured_mode: StructuredMode = "json_object",
        max_retries: int = 5,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.model_id = model_id
        self._sdk_factory = sdk_factory
        self._sdk: Any = None
        self._cache = cache
        self._limiter = limiter
        self._tracker = tracker
        self._token_log = token_log
        self._structured_mode = structured_mode
        self._max_retries = max_retries
        self._sleep = sleep

    def is_cached(self, messages: Sequence[ChatMessage], schema: dict[str, Any]) -> bool:
        return self._cache.get(self._key(messages, schema)) is not None

    def generate_structured(
        self, messages: Sequence[ChatMessage], schema: dict[str, Any]
    ) -> dict[str, Any]:
        key = self._key(messages, schema)
        cached = self._cache.get(key)
        if cached is not None:
            self._tracker.cache_hits += 1
            logger.info("Réponse LLM servie par le cache.")
            return cached
        reason = self._tracker.exhausted_reason()
        if reason is not None:
            raise LLMBudgetExceededError(reason)
        response = self._call_with_retries(messages, schema)
        self._cache.put(key, response)
        return response

    def _key(self, messages: Sequence[ChatMessage], schema: dict[str, Any]) -> str:
        return cache_key(f"{self.model_id}|{self._structured_mode}", messages, schema)

    def _call_with_retries(
        self, messages: Sequence[ChatMessage], schema: dict[str, Any]
    ) -> dict[str, Any]:
        prompt_chars = sum(len(m.content) for m in messages) + len(json.dumps(schema))
        tokens = prompt_chars // CHARS_PER_TOKEN + ESTIMATED_COMPLETION_TOKENS
        if self._sdk is None:
            self._sdk = self._sdk_factory()
        for attempt in range(self._max_retries + 1):
            # Chaque tentative (y compris les reprises) respecte l'espacement minimal : des
            # reprises rapprochées ne doivent pas, à elles seules, dépasser la limite serveur.
            self._limiter.acquire(tokens)
            try:
                completion = self._sdk.chat.completions.create(**self._request(messages, schema))
            except groq.RateLimitError as error:
                if attempt == self._max_retries:
                    raise LLMUnavailableError(
                        f"Limite de débit Groq persistante après {self._max_retries} reprises."
                    ) from error
                delay = self._retry_delay(error, attempt)
                logger.warning("429 reçu, nouvelle tentative dans %.1f s", delay)
                self._sleep(delay)
                continue
            except _NON_RETRYABLE_ERRORS as error:
                raise LLMUnavailableError(f"Erreur de configuration Groq : {error}") from error
            except groq.APIError as error:
                # Ex. erreur ponctuelle de validation JSON côté Groq (`json_validate_failed`) :
                # une reprise identique (temperature=0) peut suffire si l'incident est passager.
                if attempt == self._max_retries:
                    raise LLMUnavailableError(
                        f"Erreur de l'API Groq persistante après {self._max_retries} reprises : "
                        f"{error}"
                    ) from error
                delay = _backoff(attempt)
                logger.warning("Erreur API Groq (%s), nouvelle tentative dans %.1f s", error, delay)
                self._sleep(delay)
                continue
            return self._parse(completion)
        raise AssertionError("inaccessible")  # pragma: no cover

    def _request(self, messages: Sequence[ChatMessage], schema: dict[str, Any]) -> dict[str, Any]:
        sent = [{"role": m.role, "content": m.content} for m in messages]
        if self._structured_mode == "json_schema":
            response_format: dict[str, Any] = {
                "type": "json_schema",
                "json_schema": {"name": "extraction", "schema": schema, "strict": False},
            }
        else:
            # Mode JSON libre (ex. llama-3.1-8b-instant) : le schéma passe par le prompt.
            sent.insert(1, {"role": "system", "content": _schema_instruction(schema)})
            response_format = {"type": "json_object"}
        return {
            "model": self.model_id,
            "messages": sent,
            "temperature": 0,
            "response_format": response_format,
        }

    @staticmethod
    def _retry_delay(error: groq.RateLimitError, attempt: int) -> float:
        retry_after = error.response.headers.get("retry-after")
        try:
            return float(retry_after) if retry_after is not None else _backoff(attempt)
        except ValueError:
            return _backoff(attempt)

    def _parse(self, completion: Any) -> dict[str, Any]:
        usage = completion.usage
        self._tracker.calls += 1
        self._tracker.tokens += usage.total_tokens
        self._token_log.append(self.model_id, usage.prompt_tokens, usage.completion_tokens)
        try:
            parsed = json.loads(completion.choices[0].message.content)
        except (TypeError, json.JSONDecodeError) as error:
            raise LLMResponseError("Réponse du LLM non JSON.") from error
        if not isinstance(parsed, dict):
            raise LLMResponseError("Réponse du LLM : un objet JSON était attendu.")
        return parsed


def _compact(node: Any) -> Any:
    """Schéma sans titres ni descriptions (le prompt les couvre), pour économiser des jetons."""
    if isinstance(node, dict):
        return {k: _compact(v) for k, v in node.items() if k not in _VERBOSE_KEYS}
    if isinstance(node, list):
        return [_compact(item) for item in node]
    return node


def _schema_instruction(schema: dict[str, Any]) -> str:
    compact = json.dumps(_compact(schema), ensure_ascii=False, separators=(",", ":"))
    return f"Réponds uniquement par un objet JSON valide respectant ce schéma JSON :\n{compact}"


def _backoff(attempt: int) -> float:
    return min(2.0**attempt, MAX_BACKOFF_SECONDS)
