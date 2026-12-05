from pathlib import Path

from typer.testing import CliRunner

from etics.interfaces.cli.main import app
from tests.fixtures.pdf_builder import write_synthetic_contract

runner = CliRunner()


def test_inspect_prints_numbered_anonymized_paragraphs(tmp_path: Path) -> None:
    pdf = write_synthetic_contract(tmp_path / "contrat.pdf")

    result = runner.invoke(app, ["inspect", str(pdf)])

    assert result.exit_code == 0
    assert "[P1] CONTRAT DE TRAVAIL" in result.output
    assert "[EMAIL]" in result.output
    assert "paul.durand@example.org" not in result.output
    assert "06 12 34 56 78" not in result.output
    assert "FR76" not in result.output


def test_inspect_reports_unreadable_file_with_exit_code_1(tmp_path: Path) -> None:
    broken = tmp_path / "casse.pdf"
    broken.write_bytes(b"pas un pdf")

    result = runner.invoke(app, ["inspect", str(broken)])

    assert result.exit_code == 1
    assert "PDF illisible" in result.output
