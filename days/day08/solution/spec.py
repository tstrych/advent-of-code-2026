"""The parsed description of the password."""

import random
import string
from dataclasses import dataclass

from days.day08.solution.constants import (
    GEN_ALPHABET,
    GEN_SEED_SIZES,
    GEN_SIZE_MAX,
    GEN_START_MAX,
    LABEL_SEPARATOR,
    SEED_LABEL,
    SIZE_LABEL,
    START_LABEL,
)
from lib.parsing import lines


@dataclass(frozen=True)
class PasswordSpec:
    """Seed letters, 1-based start and size of the password."""

    seed: str
    start: int
    size: int


def read_labelled_texts(text: str) -> dict[str, str]:
    """Split every non-empty line on its first label separator."""
    labelled: dict[str, str] = {}
    for line in lines(text):
        label, _, rest = line.partition(LABEL_SEPARATOR)
        labelled[label] = rest
    return labelled


def require_label(labelled: dict[str, str], label: str) -> str:
    """Return the text of a label or raise naming the labels found."""
    if label not in labelled:
        raise ValueError(f"missing label {label!r}; found {sorted(labelled)}")
    return labelled[label]


def require_positive(label: str, number_text: str) -> int:
    """Read a positive integer text of a label."""
    number = int(number_text)
    if number < 1:
        raise ValueError(f"{label} must be at least 1, got {number}")
    return number


def require_seed(seed: str) -> str:
    """Check the seed is only lowercase letters."""
    if not seed or any(letter not in string.ascii_lowercase for letter in seed):
        raise ValueError(f"seed must be lowercase letters, got {seed!r}")
    return seed


def random_text(rng: random.Random) -> str:
    """A random small input text in the three-line format."""
    seed_size = rng.choice(GEN_SEED_SIZES)
    seed = "".join(rng.choices(GEN_ALPHABET, k=seed_size))
    start = rng.randint(1, GEN_START_MAX)
    size = rng.randint(1, GEN_SIZE_MAX)
    return f"{SEED_LABEL}: {seed}\n{START_LABEL}: {start}\n{SIZE_LABEL}: {size}\n"


def parse_password_spec(text: str) -> PasswordSpec:
    """Parse the three labelled lines into a PasswordSpec."""
    labelled = read_labelled_texts(text)
    return PasswordSpec(
        seed=require_seed(require_label(labelled, SEED_LABEL)),
        start=require_positive(START_LABEL, require_label(labelled, START_LABEL)),
        size=require_positive(SIZE_LABEL, require_label(labelled, SIZE_LABEL)),
    )
