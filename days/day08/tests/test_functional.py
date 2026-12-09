"""Literal texts parsed and solved."""

import pytest

from days.day08.solution import solve

pytestmark = pytest.mark.functional


@pytest.mark.parametrize(
    ("text", "password"),
    [
        ("Seed: ab\nPassword start: 3\nPassword length: 4\n", "aabb"),
        ("Seed: ab\nPassword start: 1\nPassword length: 2\n", "ab"),
        ("Seed: abcde\nPassword start: 9\nPassword length: 3\n", "edc"),
    ],
)
def test_part1_reads_password(text: str, password: str) -> None:
    """Passwords inside the seed, across blocks and exactly one block."""
    assert solve.part1(solve.parse(text)) == password


def test_uniform_seed() -> None:
    """A uniform seed gives uniform passwords in both parts."""
    spec = solve.parse("Seed: zz\nPassword start: 5\nPassword length: 4\n")
    assert solve.part1(spec) == "zzzz"
    assert solve.part2(spec) == "zzzz"


@pytest.mark.parametrize(
    ("text", "password"),
    [
        ("Seed: abcde\nPassword start: 60\nPassword length: 1\n", "e"),
        ("Seed: abcde\nPassword start: 61\nPassword length: 2\n", "de"),
    ],
)
def test_part2_slices_of_example(text: str, password: str) -> None:
    """Shorter passwords are slices of the example's second answer."""
    assert solve.part2(solve.parse(text)) == password


def test_labels_in_any_order() -> None:
    """Label order is free and outer blank lines are dropped."""
    text = "\n\nPassword length: 2\nSeed: ab\nPassword start: 1\n\n"
    assert solve.part1(solve.parse(text)) == "ab"


def test_one_letter_seed_fails() -> None:
    """A one-letter seed cannot be extended past its first step."""
    spec = solve.parse("Seed: a\nPassword start: 1\nPassword length: 3\n")
    with pytest.raises(ValueError, match="seed too short for step 2"):
        solve.part1(spec)


def test_start_must_be_positive() -> None:
    """A zero start is rejected when parsing."""
    with pytest.raises(ValueError, match="Password start must be at least 1, got 0"):
        solve.parse("Seed: ab\nPassword start: 0\nPassword length: 2\n")
