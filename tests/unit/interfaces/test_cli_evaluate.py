from pathlib import Path

import pytest
from typer.testing import CliRunner

from etics.interfaces.cli.main import app

runner = CliRunner()


@pytest.fixture(autouse=True)
def no_database(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("DATABASE_URL", "")


@pytest.mark.parametrize("arguments", [["load-warehouse"], ["evaluate", "--split", "dev"]])
def test_commands_needing_the_database_explain_how_to_configure_it(arguments: list[str]) -> None:
    result = runner.invoke(app, arguments)

    assert result.exit_code == 1
    assert "DATABASE_URL" in result.output


def test_evaluate_requires_a_split() -> None:
    assert runner.invoke(app, ["evaluate"]).exit_code == 2
