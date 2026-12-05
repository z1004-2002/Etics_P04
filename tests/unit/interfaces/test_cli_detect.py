from pathlib import Path

import pytest
from typer.testing import CliRunner

from etics.interfaces.cli.main import app

runner = CliRunner()


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("LLM_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("LLM_BACKEND", "stub")
    monkeypatch.setenv("DATABASE_URL", "")


@pytest.mark.parametrize(
    "arguments",
    [
        ["dataset", "split"],
        ["train-classifier"],
        ["detect", "--method", "rules", "--split", "dev"],
    ],
)
def test_commands_needing_the_database_explain_how_to_configure_it(arguments: list[str]) -> None:
    result = runner.invoke(app, arguments)

    assert result.exit_code == 1
    assert "DATABASE_URL" in result.output


def test_detect_refuses_an_unknown_split() -> None:
    result = runner.invoke(app, ["detect", "--method", "rules", "--split", "tout"])

    assert result.exit_code == 2


def test_detect_requires_a_split() -> None:
    result = runner.invoke(app, ["detect", "--method", "rules"])

    assert result.exit_code == 2
