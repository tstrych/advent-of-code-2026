"""Reading and checking the password spec."""

import random

import pytest

from days.day08.solution.constants import SEED_LABEL
from days.day08.solution.spec import (
    PasswordSpec,
    parse_password_spec,
    random_text,
    read_labelled_texts,
    require_label,
    require_positive,
    require_seed,
)

pytestmark = pytest.mark.unit

EXAMPLE_TEXT = "Seed: abcde\nPassword start: 60\nPassword length: 8\n"
EXAMPLE_SPEC = PasswordSpec(seed="abcde", start=60, size=8)


def test_read_labelled_texts() -> None:
    """Each line becomes a label and its text."""
    text = "Seed: ab\nPassword start: 3\nPassword length: 4\n"
    expected = {"Seed": "ab", "Password start": "3", "Password length": "4"}
    assert read_labelled_texts(text) == expected


def test_read_labelled_texts_splits_once() -> None:
    """Outer blank lines are dropped and only the first separator splits."""
    assert read_labelled_texts("\nSeed: a: b\n") == {"Seed": "a: b"}


def test_read_labelled_texts_junk_and_repeats() -> None:
    """A line without separator has an empty text and the last label wins."""
    assert read_labelled_texts("junk") == {"junk": ""}
    assert read_labelled_texts("Seed: ab\nSeed: cd") == {"Seed": "cd"}


def test_require_label() -> None:
    """A present label is returned and a missing one is named."""
    labelled = {SEED_LABEL: "ab"}
    assert require_label(labelled, SEED_LABEL) == "ab"
    with pytest.raises(ValueError, match=r"missing label 'Password start'; found \['Seed'\]"):
        require_label(labelled, "Password start")


@pytest.mark.parametrize(("number_text", "number"), [("1", 1), ("60", 60)])
def test_require_positive_accepts(number_text: str, number: int) -> None:
    """Positive integers are read."""
    assert require_positive("Password start", number_text) == number


@pytest.mark.parametrize(
    ("label", "number_text", "message"),
    [
        ("Password start", "0", "Password start must be at least 1, got 0"),
        ("Password length", "-3", "got -3"),
        ("Password length", "x", "invalid literal"),
    ],
)
def test_require_positive_rejects(label: str, number_text: str, message: str) -> None:
    """Non-positive and non-integer texts are rejected."""
    with pytest.raises(ValueError, match=message):
        require_positive(label, number_text)


def test_require_seed() -> None:
    """Only non-empty lowercase letters pass."""
    assert require_seed("abcde") == "abcde"
    with pytest.raises(ValueError, match="seed must be lowercase letters, got ''"):
        require_seed("")
    with pytest.raises(ValueError, match="got 'abC'"):
        require_seed("abC")
    with pytest.raises(ValueError, match="got 'a1'"):
        require_seed("a1")


def test_parse_password_spec() -> None:
    """The example parses and a missing line is reported."""
    assert parse_password_spec(EXAMPLE_TEXT) == EXAMPLE_SPEC
    with pytest.raises(ValueError, match="missing label 'Password length'"):
        parse_password_spec("Seed: ab\nPassword start: 3\n")


def test_random_text_has_three_labelled_lines() -> None:
    """The generator writes the three labels in order."""
    seed_line, start_line, size_line = random_text(random.Random(0)).splitlines()
    assert seed_line.startswith("Seed: ")
    assert start_line.startswith("Password start: ")
    assert size_line.startswith("Password length: ")
