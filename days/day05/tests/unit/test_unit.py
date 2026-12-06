"""Unit tests of button classification and parsing."""

import pytest

from days.day05.solution.buttons.model import Button, ButtonKind
from days.day05.solution.buttons.parsing import (
    classify,
    classify_symbolic,
    is_symbolic,
    operands,
    parse_button,
)
from days.day05.tests.unit.cases_parse import (
    CLASSIFY_TEXT,
    OPERAND_TEXT,
    PARSE_TEXT,
    SYMBOLIC_KIND_TEXT,
    SYMBOLIC_TEXT,
)
from days.day05.tests.unit.tables import table

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("row", table(SYMBOLIC_TEXT))
def test_is_symbolic(row: tuple[str, ...]) -> None:
    """Only oct, bksp and replace tokens are symbolic."""
    token, flag = row
    assert is_symbolic(token) is (flag == "yes")


@pytest.mark.parametrize("row", table(SYMBOLIC_KIND_TEXT))
def test_classify_symbolic(row: tuple[str, ...]) -> None:
    """Symbolic tokens map to their kind."""
    token, kind = row
    assert classify_symbolic(token) is ButtonKind[kind]


@pytest.mark.parametrize("row", table(CLASSIFY_TEXT))
def test_classify(row: tuple[str, ...]) -> None:
    """Every token shape maps to its kind."""
    token, kind = row
    assert classify(token) is ButtonKind[kind]


@pytest.mark.parametrize("bad_token", ["abc", "", "-3", "octa"])
def test_classify_rejects_unknown(bad_token: str) -> None:
    """Unknown tokens raise a ValueError naming the token and the expectation."""
    with pytest.raises(ValueError, match="expected") as raised:
        classify(bad_token)
    assert repr(bad_token) in str(raised.value)


@pytest.mark.parametrize("row", table(OPERAND_TEXT))
def test_operands(row: tuple[str, ...]) -> None:
    """Operand and replacement text are split per kind."""
    kind, token, operand, replacement = row
    assert operands(ButtonKind[kind], token) == (operand, replacement)


@pytest.mark.parametrize("row", table(PARSE_TEXT))
def test_parse_button(row: tuple[str, ...]) -> None:
    """Each token parses to the expected button."""
    token, kind, operand, replacement = row
    assert parse_button(token) == Button(ButtonKind[kind], operand, replacement)
