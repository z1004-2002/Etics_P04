from pathlib import Path

import pytest
from typer.testing import CliRunner

from etics.interfaces.cli.main import app
from tests.fixtures.pdf_builder import write_synthetic_contract

runner = CliRunner()


@pytest.fixture(autouse=True)
def isolated_llm(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("LLM_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("GROQ_MODEL_INGESTION", "openai/gpt-oss-20b")
    monkeypatch.setenv("LLM_BACKEND", "groq")


def test_dry_run_shows_model_calls_and_tokens_without_any_call(tmp_path: Path) -> None:
    pdf = write_synthetic_contract(tmp_path / "contrat.pdf")

    result = runner.invoke(app, ["extract", str(pdf), "--dry-run"])

    assert result.exit_code == 0
    assert "[dry-run] modèle=openai/gpt-oss-20b appels=1" in result.output
    assert "aucun appel effectué" in result.output


def test_real_extraction_without_api_key_fails_with_a_clear_message(tmp_path: Path) -> None:
    pdf = write_synthetic_contract(tmp_path / "contrat.pdf")

    result = runner.invoke(app, ["extract", str(pdf)])

    assert result.exit_code == 1
    assert "GROQ_API_KEY" in result.output
