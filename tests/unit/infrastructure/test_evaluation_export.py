from pathlib import Path

from etics.application.evaluation_export import BASELINE_METHOD_NAME
from etics.domain.value_objects import Split
from etics.infrastructure.evaluation_export import CsvEvaluationExport

ROW = {"methode": "regles/-/-", "f1": "0.80", "f1_ic95": "[0.60; 0.90]"}
BASELINE_ROW = {"methode": BASELINE_METHOD_NAME, "exactitude": "0.5500"}


def test_write_creates_a_csv_per_file_under_the_split_folder(tmp_path: Path) -> None:
    paths = CsvEvaluationExport().write(Split.DEV, [ROW], [], [], tmp_path)

    names = {p.name for p in paths}
    assert {"methodes.csv", "faux_negatifs.csv", "signalees_non_toxique.csv"} <= names
    content = (tmp_path / "dev" / "methodes.csv").read_text(encoding="utf-8-sig")
    assert "regles/-/-" in content


def test_empty_rows_still_produce_an_existing_but_empty_csv(tmp_path: Path) -> None:
    CsvEvaluationExport().write(Split.TEST, [], [], [], tmp_path)

    path = tmp_path / "test" / "faux_negatifs.csv"
    assert path.exists()
    assert path.read_text(encoding="utf-8-sig") == ""


def test_figure_is_written_when_at_least_one_method_has_an_f1(tmp_path: Path) -> None:
    paths = CsvEvaluationExport().write(Split.DEV, [ROW], [], [], tmp_path)

    figure = tmp_path / "dev" / "comparaison_f1.png"
    assert figure in paths
    assert figure.exists()


def test_rows_with_different_keys_do_not_crash_the_writer(tmp_path: Path) -> None:
    paths = CsvEvaluationExport().write(Split.DEV, [ROW, BASELINE_ROW], [], [], tmp_path)

    content = (tmp_path / "dev" / "methodes.csv").read_text(encoding="utf-8-sig")
    assert BASELINE_METHOD_NAME in content
    assert paths  # pas d'exception


def test_figure_is_still_written_with_a_baseline_row_present(tmp_path: Path) -> None:
    paths = CsvEvaluationExport().write(Split.DEV, [ROW, BASELINE_ROW], [], [], tmp_path)

    figure = tmp_path / "dev" / "comparaison_f1.png"
    assert figure in paths
    assert figure.exists()


def test_no_figure_when_no_method_has_an_f1(tmp_path: Path) -> None:
    row_without_f1 = {"methode": "regles/-/-", "f1": ""}

    paths = CsvEvaluationExport().write(Split.DEV, [row_without_f1], [], [], tmp_path)

    assert (tmp_path / "dev" / "comparaison_f1.png") not in paths
