"""Unit tests for lib/records: Record is frozen, strict and closed; MutableRecord checks every assignment."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from lib.records import MutableRecord, Record

pytestmark = pytest.mark.unit

ROW = 3
COL = 4


class Spot(Record):
    """A cell on a grid."""

    row: int
    col: int
    tags: tuple[str, ...] = ()


class Tally(MutableRecord):
    """A tally that grows."""

    total: int


def test_equal_records_hash_alike() -> None:
    """Records with the same fields are equal and can share a set slot."""
    spots = {Spot(row=ROW, col=COL), Spot(row=ROW, col=COL)}
    assert spots == {Spot(row=ROW, col=COL)}


@pytest.mark.parametrize("field_name", ["row", "tags"])
def test_record_refuses_assignment(field_name: str) -> None:
    """A Record never changes after it is made."""
    spot = Spot(row=ROW, col=COL)
    with pytest.raises(ValidationError, match="frozen"):
        setattr(spot, field_name, COL)


@pytest.mark.parametrize(
    ("row", "tags"),
    [
        (str(ROW), ()),
        (ROW, ["a"]),
    ],
)
def test_record_refuses_coercion(row: object, tags: object) -> None:
    """Strict: a string is not an int and a list is not a tuple."""
    with pytest.raises(ValidationError):
        Spot.model_validate({"row": row, "col": COL, "tags": tags})


def test_record_refuses_unknown_fields() -> None:
    """A misspelt field is an error, not silently dropped."""
    with pytest.raises(ValidationError, match="Extra inputs"):
        Spot.model_validate({"row": ROW, "col": COL, "colour": "red"})


@pytest.mark.parametrize("field_name", ["total"])
def test_mutable_record_checks_assignment(field_name: str) -> None:
    """A MutableRecord accepts a value of its field's type and refuses any other."""
    counter = Tally(total=ROW)
    counter.total += 1
    assert counter.total == ROW + 1
    with pytest.raises(ValidationError):
        setattr(counter, field_name, str(COL))
