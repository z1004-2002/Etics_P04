import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import groq
import httpx
import pytest

from etics.application.dto import ChatMessage
from etics.application.errors import (
    ExtractionRejectedError,
    LLMBudgetExceededError,
    LLMResponseError,
    LLMUnavailableError,
)
from etics.infrastructure.llm.cache import DiskLlmCache, cache_key
from etics.infrastructure.llm.groq_client import GroqLLMClient, StructuredMode
from etics.infrastructure.llm.prompt_provider import FilePromptProvider
from etics.infrastructure.llm.rate_limiter import TokenRateLimiter
from etics.infrastructure.llm.usage import LLMUsageTracker, TokenLog, summarize_token_log

SCHEMA: dict[str, Any] = {"type": "object"}
MESSAGES = [ChatMessage("system", "s"), ChatMessage("user", "contenu anonymisé")]


def completion(payload: object = None, total: int = 100) -> SimpleNamespace:
    content = json.dumps({"ok": True} if payload is None else payload)
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
        usage=SimpleNamespace(total_tokens=total, prompt_tokens=total - 10, completion_tokens=10),
    )


def rate_limit_error(retry_after: str | None) -> groq.RateLimitError:
    headers = {"retry-after": retry_after} if retry_after is not None else {}
    request = httpx.Request("POST", "https://api.groq.com/x")
    response = httpx.Response(429, headers=headers, request=request)
    return groq.RateLimitError("limite", response=response, body=None)


def api_error(status: int, cls: type[groq.APIStatusError] = groq.BadRequestError) -> Exception:
    request = httpx.Request("POST", "https://api.groq.com/x")
    response = httpx.Response(status, request=request)
    return cls("erreur", response=response, body=None)


class FakeSdk:
    """Rejoue des réponses ou des exceptions, dans l'ordre."""

    def __init__(self, *script: object) -> None:
        self._script = list(script)
        self.requests: list[dict[str, Any]] = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs: Any) -> Any:
        self.requests.append(kwargs)
        item = self._script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


class Setup:
    def __init__(
        self,
        tmp_path: Path,
        sdk: FakeSdk,
        *,
        max_calls: int = 10,
        budget: int = 10_000,
        retries: int = 3,
        model: str = "m1",
        mode: StructuredMode = "json_schema",
    ) -> None:
        self.sleeps: list[float] = []
        self.sdk = sdk
        self.factory_calls = 0
        self.tracker = LLMUsageTracker(max_calls, budget)
        self.log_path = tmp_path / "usage.jsonl"
        self.cache = DiskLlmCache(tmp_path / "cache")
        self.client = GroqLLMClient(
            sdk_factory=self._factory,
            model_id=model,
            cache=self.cache,
            limiter=TokenRateLimiter(10**9),
            tracker=self.tracker,
            token_log=TokenLog(self.log_path),
            structured_mode=mode,
            max_retries=retries,
            sleep=self.sleeps.append,
        )

    def _factory(self) -> FakeSdk:
        self.factory_calls += 1
        return self.sdk


def test_request_uses_temperature_zero_json_schema_and_model(tmp_path: Path) -> None:
    setup = Setup(tmp_path, FakeSdk(completion()))

    result = setup.client.generate_structured(MESSAGES, SCHEMA)

    request = setup.sdk.requests[0]
    assert result == {"ok": True}
    assert request["temperature"] == 0
    assert request["model"] == "m1"
    assert request["response_format"]["type"] == "json_schema"
    assert request["messages"][1] == {"role": "user", "content": "contenu anonymisé"}


def test_json_object_mode_injects_the_schema_in_the_prompt_without_json_schema_format(
    tmp_path: Path,
) -> None:
    schema = {"type": "object", "title": "Titre", "properties": {"a": {"description": "d"}}}
    setup = Setup(tmp_path, FakeSdk(completion()), mode="json_object")

    setup.client.generate_structured(MESSAGES, schema)

    request = setup.sdk.requests[0]
    injected = request["messages"][1]
    assert request["response_format"] == {"type": "json_object"}
    assert injected["role"] == "system"
    assert "JSON" in injected["content"]
    assert '"properties"' in injected["content"]
    assert "Titre" not in injected["content"]
    assert request["messages"][2]["content"] == "contenu anonymisé"


def test_cache_distinguishes_structured_modes(tmp_path: Path) -> None:
    schema_mode = Setup(tmp_path, FakeSdk(completion()), mode="json_schema")
    object_mode = Setup(tmp_path, FakeSdk(completion()), mode="json_object")
    schema_mode.client.generate_structured(MESSAGES, SCHEMA)

    assert not object_mode.client.is_cached(MESSAGES, SCHEMA)


def test_second_identical_call_is_served_by_cache_without_new_call(tmp_path: Path) -> None:
    setup = Setup(tmp_path, FakeSdk(completion()))
    setup.client.generate_structured(MESSAGES, SCHEMA)

    again = setup.client.generate_structured(MESSAGES, SCHEMA)

    assert again == {"ok": True}
    assert len(setup.sdk.requests) == 1
    assert (setup.tracker.calls, setup.tracker.cache_hits) == (1, 1)
    assert setup.client.is_cached(MESSAGES, SCHEMA)


def test_cache_is_not_shared_between_models_or_messages(tmp_path: Path) -> None:
    assert cache_key("a", MESSAGES, SCHEMA) != cache_key("b", MESSAGES, SCHEMA)
    assert cache_key("a", MESSAGES, SCHEMA) != cache_key("a", MESSAGES[:1], SCHEMA)
    assert cache_key("a", MESSAGES, SCHEMA) != cache_key("a", MESSAGES, {"type": "array"})


def test_sdk_is_not_created_when_everything_is_cached_or_dry_run(tmp_path: Path) -> None:
    setup = Setup(tmp_path, FakeSdk(completion()))

    assert not setup.client.is_cached(MESSAGES, SCHEMA)

    assert setup.factory_calls == 0


def test_429_waits_for_retry_after_header_then_succeeds(tmp_path: Path) -> None:
    setup = Setup(tmp_path, FakeSdk(rate_limit_error("7"), completion()))

    setup.client.generate_structured(MESSAGES, SCHEMA)

    assert setup.sleeps == [7.0]


def test_429_without_header_uses_exponential_backoff(tmp_path: Path) -> None:
    setup = Setup(tmp_path, FakeSdk(rate_limit_error(None), rate_limit_error(None), completion()))

    setup.client.generate_structured(MESSAGES, SCHEMA)

    assert setup.sleeps == [1.0, 2.0]


def test_persistent_429_ends_with_unavailable_error(tmp_path: Path) -> None:
    errors = [rate_limit_error("1") for _ in range(3)]
    setup = Setup(tmp_path, FakeSdk(*errors), retries=2)

    with pytest.raises(LLMUnavailableError, match="2 reprises"):
        setup.client.generate_structured(MESSAGES, SCHEMA)

    assert len(setup.sdk.requests) == 3


def test_a_transient_api_error_is_retried_then_succeeds(tmp_path: Path) -> None:
    setup = Setup(tmp_path, FakeSdk(api_error(400), completion()))

    result = setup.client.generate_structured(MESSAGES, SCHEMA)

    assert result == {"ok": True}
    assert setup.sleeps == [1.0]


def test_a_persistent_api_error_ends_with_unavailable_error(tmp_path: Path) -> None:
    errors = [api_error(400) for _ in range(3)]
    setup = Setup(tmp_path, FakeSdk(*errors), retries=2)

    with pytest.raises(LLMUnavailableError, match="2 reprises"):
        setup.client.generate_structured(MESSAGES, SCHEMA)

    assert len(setup.sdk.requests) == 3


@pytest.mark.parametrize(
    "cls", [groq.AuthenticationError, groq.PermissionDeniedError, groq.NotFoundError]
)
def test_a_configuration_error_is_never_retried(
    tmp_path: Path, cls: type[groq.APIStatusError]
) -> None:
    setup = Setup(tmp_path, FakeSdk(api_error(401, cls), completion()))

    with pytest.raises(LLMUnavailableError, match="configuration"):
        setup.client.generate_structured(MESSAGES, SCHEMA)

    assert len(setup.sdk.requests) == 1


def test_retries_also_respect_the_rate_limiter_minimum_interval(tmp_path: Path) -> None:
    clock = {"now": 0.0}
    sleeps: list[float] = []

    def sleep(seconds: float) -> None:
        sleeps.append(seconds)
        clock["now"] += seconds

    limiter = TokenRateLimiter(10**9, min_interval=5.0, sleep=sleep, now=lambda: clock["now"])
    client = GroqLLMClient(
        sdk_factory=lambda: FakeSdk(rate_limit_error("1"), completion()),
        model_id="m1",
        cache=DiskLlmCache(tmp_path / "cache"),
        limiter=limiter,
        tracker=LLMUsageTracker(10, 10_000),
        token_log=TokenLog(tmp_path / "usage.jsonl"),
        sleep=sleep,
    )

    client.generate_structured(MESSAGES, SCHEMA)

    # 1.0 (retry-after du 429), puis le reste de l'espacement minimal (5.0 - 1.0 déjà écoulée).
    assert sleeps == [1.0, 4.0]


def test_call_ceiling_stops_cleanly_but_cache_still_answers(tmp_path: Path) -> None:
    setup = Setup(tmp_path, FakeSdk(completion()), max_calls=1)
    setup.client.generate_structured(MESSAGES, SCHEMA)

    other = [ChatMessage("user", "autre")]
    with pytest.raises(LLMBudgetExceededError, match="plafond d'appels"):
        setup.client.generate_structured(other, SCHEMA)

    assert setup.client.generate_structured(MESSAGES, SCHEMA) == {"ok": True}
    assert len(setup.sdk.requests) == 1


def test_token_budget_stops_after_it_is_reached(tmp_path: Path) -> None:
    setup = Setup(tmp_path, FakeSdk(completion(total=50)), budget=50)
    setup.client.generate_structured(MESSAGES, SCHEMA)

    with pytest.raises(LLMBudgetExceededError, match="budget de jetons"):
        setup.client.generate_structured([ChatMessage("user", "autre")], SCHEMA)


def test_token_log_records_usage_without_any_contract_text(tmp_path: Path) -> None:
    setup = Setup(tmp_path, FakeSdk(completion(total=100)))
    setup.client.generate_structured(MESSAGES, SCHEMA)

    line = json.loads(setup.log_path.read_text(encoding="utf-8").strip())

    assert (line["model"], line["prompt_tokens"], line["completion_tokens"]) == ("m1", 90, 10)
    assert "anonymisé" not in json.dumps(line)


def test_summarize_token_log_aggregates_by_model(tmp_path: Path) -> None:
    path = tmp_path / "usage.jsonl"
    TokenLog(path).append("m1", 100, 10)
    TokenLog(path).append("m1", 50, 5)
    TokenLog(path).append("m2", 20, 2)

    totals = summarize_token_log(path)

    assert (totals["m1"].calls, totals["m1"].prompt_tokens, totals["m1"].completion_tokens) == (
        2,
        150,
        15,
    )
    assert totals["m2"].calls == 1


def test_summarize_token_log_without_a_file_is_empty(tmp_path: Path) -> None:
    assert summarize_token_log(tmp_path / "missing.jsonl") == {}


@pytest.mark.parametrize("content", ["pas du json", "[1, 2]"])
def test_non_object_json_is_a_response_error(tmp_path: Path, content: str) -> None:
    broken = completion()
    broken.choices[0].message.content = content
    setup = Setup(tmp_path, FakeSdk(broken))

    with pytest.raises(LLMResponseError):
        setup.client.generate_structured(MESSAGES, SCHEMA)


def test_rate_limiter_waits_when_window_is_full() -> None:
    clock = {"now": 0.0}
    sleeps: list[float] = []

    def sleep(seconds: float) -> None:
        sleeps.append(seconds)
        clock["now"] += seconds

    limiter = TokenRateLimiter(100, sleep=sleep, now=lambda: clock["now"])
    limiter.acquire(80)
    limiter.acquire(10)

    limiter.acquire(30)

    assert len(sleeps) == 1
    assert 59 < sleeps[0] < 61


def test_rate_limiter_does_not_block_a_request_larger_than_the_limit() -> None:
    limiter = TokenRateLimiter(100, sleep=lambda _: pytest.fail("ne doit pas attendre"))

    limiter.acquire(5000)


def test_min_interval_is_enforced_between_two_calls() -> None:
    clock = {"now": 0.0}
    sleeps: list[float] = []

    def sleep(seconds: float) -> None:
        sleeps.append(seconds)
        clock["now"] += seconds

    limiter = TokenRateLimiter(10**9, min_interval=5.0, sleep=sleep, now=lambda: clock["now"])
    limiter.acquire(1)

    limiter.acquire(1)

    assert sleeps == [5.0]


def test_min_interval_does_not_wait_if_already_elapsed() -> None:
    clock = {"now": 0.0}

    limiter = TokenRateLimiter(
        10**9,
        min_interval=5.0,
        sleep=lambda _: pytest.fail("ne doit pas attendre"),
        now=lambda: clock["now"],
    )
    limiter.acquire(1)
    clock["now"] += 6.0

    limiter.acquire(1)


def test_disk_cache_roundtrip_and_miss(tmp_path: Path) -> None:
    cache = DiskLlmCache(tmp_path / "c")

    assert cache.get("k") is None
    cache.put("k", {"a": 1})

    assert cache.get("k") == {"a": 1}
    assert not list((tmp_path / "c").glob("*.tmp"))


def test_prompt_provider_loads_versioned_prompt() -> None:
    prompts = Path(__file__).resolve().parents[3] / "prompts"

    prompt = FilePromptProvider(prompts).load("extraction_v1")

    assert prompt.version == "extraction_v1"
    assert "paragraph_ids" in prompt.text


def test_prompt_provider_rejects_unknown_prompt(tmp_path: Path) -> None:
    with pytest.raises(ExtractionRejectedError, match="Prompt introuvable"):
        FilePromptProvider(tmp_path).load("absent")
