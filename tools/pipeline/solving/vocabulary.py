"""The `## Vocabulary` of a day's PLAN.md: the planner fixes the day's words, one concept each, before any code.

Every agent names types, functions, locals, modules and test files with these words (CLAUDE.md, "one concept, one
word"). An entry is a line `- `word`: what it means in this puzzle`. The solver sends a plan whose vocabulary is
missing, empty or lists a word twice back to the planner before the implementer reads it.
"""

from __future__ import annotations

from collections import Counter

from config.settings import settings
from tools.day_files import output_files


def vocabulary_words(plan: str) -> list[str]:
    """The words of the plan's vocabulary entries, in order; none when the section is missing."""
    pipeline = settings().pipeline
    _, _, after = plan.partition(pipeline.vocabulary_heading)
    section = after.partition(pipeline.next_section)[0]
    prefix = pipeline.vocabulary_entry_prefix
    entries = (line.removeprefix(prefix) for line in section.splitlines() if line.startswith(prefix))
    return [entry.partition("`")[0] for entry in entries]


def vocabulary_problems(plan: str) -> list[str]:
    """Why the plan's vocabulary cannot fix the day's words: no entries, or a word listed more than once."""
    pipeline = settings().pipeline
    words = vocabulary_words(plan)
    if not words:
        entry = f"{pipeline.vocabulary_entry_prefix}word`: what it means in this puzzle"
        return [f"PLAN.md has no `{pipeline.vocabulary_heading}` entries ({entry})"]
    counts = Counter(word.lower() for word in words)
    repeated = sorted(word for word, count in counts.items() if count > 1)
    return [f"`{pipeline.vocabulary_heading}` lists `{word}` {counts[word]} times" for word in repeated]


def plan_vocabulary_problems(day: int) -> list[str]:
    """vocabulary_problems of the day's PLAN.md, which counts as empty while it does not exist."""
    plan_file = output_files(day).plan
    return vocabulary_problems(plan_file.read_text() if plan_file.exists() else "")
