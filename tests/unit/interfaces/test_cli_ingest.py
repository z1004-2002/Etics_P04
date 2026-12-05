from pathlib import Path

import pytest
from typer.testing import CliRunner

from etics.interfaces.cli.main import app
from tests.fixtures.pdf_builder import write_synthetic_folder

runner = CliRunner()


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("LLM_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("GROQ_MODEL_INGESTION", "openai/gpt-oss-20b")
    monkeypatch.setenv("LLM_BACKEND", "stub")
    monkeypatch.setenv("DATABASE_URL", "")


def test_dry_run_reports_planned_files_labels_and_estimates_without_database(
    tmp_path: Path,
) -> None:
    folder = write_synthetic_folder(tmp_path / "contrats")

    result = runner.invoke(app, ["ingest", str(folder), "--dry-run"])

    assert result.exit_code == 0, result.output
    assert result.output.count("planifie") == 3 + 1  # 3 lignes de fichiers + le total
    assert "Total : 3 fichier(s)" in result.output
    assert "[dry-run] modèle=stub appels≤3" in result.output
    assert "base non consultée" in result.output


def test_real_run_without_database_url_fails_with_a_clear_message(tmp_path: Path) -> None:
    folder = write_synthetic_folder(tmp_path / "contrats")

    result = runner.invoke(app, ["ingest", str(folder)])

    assert result.exit_code == 1
    assert "DATABASE_URL" in result.output
