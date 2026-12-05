"""Appel réel à Groq (un seul, minuscule) ; ignoré sans GROQ_API_KEY."""

from pathlib import Path

import pytest

from etics.application.dto import ChatMessage
from etics.container import build_llm_client
from etics.infrastructure.config import Settings

pytestmark = pytest.mark.integration

SCHEMA = {
    "type": "object",
    "properties": {"ok": {"type": "boolean"}},
    "required": ["ok"],
    "additionalProperties": False,
}


def test_groq_returns_structured_json_then_serves_it_from_cache(tmp_path: Path) -> None:
    settings = Settings()
    if not settings.groq_api_key:
        pytest.skip("GROQ_API_KEY absent")
    settings = settings.model_copy(update={"llm_cache_dir": tmp_path})
    client = build_llm_client(settings, settings.groq_model_ingestion)
    messages = [ChatMessage("user", "Réponds uniquement par un JSON avec ok=true.")]

    first = client.generate_structured(messages, SCHEMA)
    second = client.generate_structured(messages, SCHEMA)

    assert first == {"ok": True}
    assert second == first
