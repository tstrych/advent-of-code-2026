"""Tests for parsing the day 8 password description."""

import pytest

from days.day08.solution.spec import PasswordSpec, parse_password_spec

pytestmark = pytest.mark.unit


def test_parses_three_labelled_lines() -> None:
    """Seed, start and size are read from their labelled lines."""
    text = "Seed: abcde\nPassword start: 60\nPassword length: 8\n"
    assert parse_password_spec(text) == PasswordSpec(seed="abcde", start=60, size=8)


def test_missing_label_names_the_label() -> None:
    """A missing label is named in the error."""
    with pytest.raises(ValueError, match="Password length"):
        parse_password_spec("Seed: abc\nPassword start: 2\n")


def test_rejects_uppercase_seed() -> None:
    """A seed must be lowercase letters only."""
    with pytest.raises(ValueError, match="ABC"):
        parse_password_spec("Seed: ABC\nPassword start: 2\nPassword length: 1\n")


def test_rejects_non_positive_start() -> None:
    """Start is 1-based so zero is invalid."""
    with pytest.raises(ValueError, match="0"):
        parse_password_spec("Seed: abc\nPassword start: 0\nPassword length: 1\n")


def test_rejects_non_positive_size() -> None:
    """Size must be at least one."""
    with pytest.raises(ValueError, match="-1"):
        parse_password_spec("Seed: abc\nPassword start: 1\nPassword length: -1\n")
