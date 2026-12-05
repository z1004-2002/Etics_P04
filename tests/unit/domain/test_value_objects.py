from decimal import Decimal

import pytest

from etics.domain.errors import EticsError, InvalidValueError
from etics.domain.value_objects import Money, ToxicityBand, ToxicityLevel


@pytest.mark.parametrize(
    ("value", "band"),
    [
        (0, ToxicityBand.LOW),
        (30, ToxicityBand.LOW),
        (31, ToxicityBand.MEDIUM),
        (70, ToxicityBand.MEDIUM),
        (71, ToxicityBand.HIGH),
        (100, ToxicityBand.HIGH),
    ],
)
def test_toxicity_level_band_boundaries(value: int, band: ToxicityBand) -> None:
    assert ToxicityLevel(value).band is band


@pytest.mark.parametrize("value", [-1, 101])
def test_toxicity_level_rejects_out_of_range(value: int) -> None:
    with pytest.raises(InvalidValueError):
        ToxicityLevel(value)


def test_domain_errors_derive_from_etics_error() -> None:
    assert issubclass(InvalidValueError, EticsError)


def test_money_rejects_negative_amount() -> None:
    with pytest.raises(InvalidValueError):
        Money(Decimal("-1"))
