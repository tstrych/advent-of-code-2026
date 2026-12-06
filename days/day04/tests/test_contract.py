"""Contract tests of the period postcondition."""

import deal
import pytest

from days.day04.solution.constants import UNKNOWN_COLOR
from days.day04.solution.period import is_positive_period, shortest_period

pytestmark = pytest.mark.contract

JOINED_EXAMPLE = "rro???g?g?????r???????g???yy?v?o???vb?g???y??v?or????r?o????????r??v?r"


@pytest.mark.parametrize(
    ("barcode", "expected"),
    [
        ("rgbrgbrgbr", 3),
        ("?rv", 2),
        ("o??v???y", 5),
        ("??bg?v??", 4),
        ("??b?????", 1),
        ("???", 1),
        (JOINED_EXAMPLE, 16),
    ],
)
def test_examples_satisfy_contract(barcode: str, expected: int) -> None:
    """The example barcodes pass the postcondition."""
    assert shortest_period(barcode) == expected


def test_positive_period_predicate() -> None:
    """One is a valid period and zero is not."""
    assert is_positive_period(1)
    assert not is_positive_period(0)


def zero_period(barcode: str) -> int:
    """Count unknown stripes, which is zero for a fully readable barcode."""
    return barcode.count(UNKNOWN_COLOR)


def test_postcondition_rejects_zero_period() -> None:
    """A function returning zero violates the postcondition."""
    checked = deal.post(is_positive_period)(zero_period)
    with pytest.raises(deal.PostContractError):
        checked("r")
