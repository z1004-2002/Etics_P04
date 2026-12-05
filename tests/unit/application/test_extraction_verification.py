import pytest

from etics.application.extraction_verification import (
    ABSENT,
    VerificationRow,
    compute_accuracy,
    values_match,
)


def row(field: str, extracted: str, truth: str) -> VerificationRow:
    return VerificationRow(1, "a.pdf", field, extracted, "", truth)


@pytest.mark.parametrize(
    ("extracted", "truth"),
    [("35.0", "35"), ("1 800,50", "1800.5"), ("  Chef  de projet", "chef de projet")],
)
def test_equivalent_values_match(extracted: str, truth: str) -> None:
    assert values_match(extracted, truth)


def test_different_values_do_not_match() -> None:
    assert not values_match("35", "39")


def test_absent_truth_matches_only_an_empty_extraction() -> None:
    assert values_match("", ABSENT)
    assert not values_match("35", ABSENT)


def test_missing_extraction_does_not_match_a_real_value() -> None:
    assert not values_match("", "35")


def test_accuracy_counts_only_verified_rows() -> None:
    rows = [
        row("weekly_hours", "35", "35"),
        row("weekly_hours", "39", "35"),
        row("job_title", "x", ""),
    ]

    by_field = {line.field: line for line in compute_accuracy(rows)}

    assert (by_field["weekly_hours"].verified, by_field["weekly_hours"].accuracy) == (2, 0.5)
    assert (by_field["job_title"].verified, by_field["job_title"].unverified) == (0, 1)
    assert by_field["job_title"].accuracy is None
