"""Token usage and API list-price cost per model, read from `claude -p --output-format json`.

The CLI reports `modelUsage` per model with `costBasis: "list"`: the pay-as-you-go API price,
which is what a day would cost without a subscription. Every day's usage is appended to
logs/usage.jsonl so the email can show the season total as well.
"""

from __future__ import annotations

import functools
from collections.abc import Iterable
from itertools import starmap
from pathlib import Path

from pydantic import BaseModel, ConfigDict
from whenever import Instant

from config.settings import project_root, settings
from tools.clock import iso_seconds

type Usage = dict[str, ModelUsage]


def usage_log() -> Path:
    """logs/usage.jsonl: one line per recorded day."""
    return project_root() / settings().paths.logs / settings().paths.usage_log


def _amount(raw: dict[str, object], key: str) -> float:
    """The number under `key`, 0 when it is missing or not a number."""
    number = raw.get(key)
    return float(number) if isinstance(number, int | float) else 0


class ModelUsage(BaseModel):
    """Tokens one model used and their API list-price cost (field names as logs/usage.jsonl stores them)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    input_tokens: int = 0
    output_tokens: int = 0
    cache_write_tokens: int = 0
    cache_read_tokens: int = 0
    cost_usd: float = 0

    @classmethod
    def from_cli(cls, raw: object) -> ModelUsage:
        """Build from one CLI modelUsage entry; a missing or non-numeric amount (or a garbled entry) counts as 0."""
        if not isinstance(raw, dict):
            return cls()
        return cls(
            input_tokens=int(_amount(raw, "inputTokens")),
            output_tokens=int(_amount(raw, "outputTokens")),
            cache_write_tokens=int(_amount(raw, "cacheCreationInputTokens")),
            cache_read_tokens=int(_amount(raw, "cacheReadInputTokens")),
            cost_usd=_amount(raw, "costUSD"),
        )

    @property
    def total_tokens(self) -> int:
        """All tokens, cached or not."""
        return self.input_tokens + self.output_tokens + self.cache_write_tokens + self.cache_read_tokens

    def __add__(self, other: ModelUsage) -> ModelUsage:
        """Sum of two usages of the same model."""
        return ModelUsage(
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
            cache_write_tokens=self.cache_write_tokens + other.cache_write_tokens,
            cache_read_tokens=self.cache_read_tokens + other.cache_read_tokens,
            cost_usd=self.cost_usd + other.cost_usd,
        )


def from_cli_output(output: dict[str, object]) -> Usage:
    """Per-model usage of one CLI run."""
    per_model = output.get("modelUsage")
    if not isinstance(per_model, dict):
        return {}
    return {str(model): ModelUsage.from_cli(raw) for model, raw in per_model.items()}


def merge(first: Usage, second: Usage) -> Usage:
    """Per-model sum of two usages."""
    merged = dict(first)
    for model, extra in second.items():
        merged[model] = merged.get(model, ModelUsage()) + extra
    return merged


def merge_all(usages: Iterable[Usage]) -> Usage:
    """Per-model sum of any number of usages."""
    return functools.reduce(merge, usages, {})


def total(usage: Usage) -> ModelUsage:
    """All models summed."""
    return sum(usage.values(), ModelUsage())


class UsageEntry(BaseModel):
    """One logs/usage.jsonl line: a day's tokens per model and when they were recorded.

    `at` stays text: lines written before the tools used `whenever` have no UTC offset, and nothing reads it back.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    day: int
    at: str
    models: dict[str, ModelUsage]


def record(day: int, usage: Usage) -> None:
    """Append one day's usage to logs/usage.jsonl."""
    log_path = usage_log()
    log_path.parent.mkdir(exist_ok=True)
    entry = UsageEntry(day=day, at=iso_seconds(Instant.now()), models=usage)
    with log_path.open("a") as log_file:
        log_file.write(f"{entry.model_dump_json()}\n")


def season() -> tuple[Usage, int]:
    """Usage summed over every recorded run, and the number of distinct days; a malformed line is a ValidationError."""
    log_path = usage_log()
    if not log_path.exists():
        return {}, 0
    entries = [UsageEntry.model_validate_json(line) for line in log_path.read_text().splitlines()]
    return merge_all(entry.models for entry in entries), len({entry.day for entry in entries})


def model_usage_line(model: str, model_usage: ModelUsage) -> str:
    """One email line: token breakdown and list-price cost for a model."""
    width = settings().formats.usage_model_column_width
    return (
        f"  {model:<{width}} input {model_usage.input_tokens:,} · output {model_usage.output_tokens:,}"
        f" · cache write {model_usage.cache_write_tokens:,} · cache read {model_usage.cache_read_tokens:,}"
        f" = {model_usage.total_tokens:,} tokens · ${model_usage.cost_usd:.2f}"
    )


def report_lines(usage: Usage) -> list[str]:
    """Email section: per-model lines, the day total and the season total so far."""
    day_total = total(usage)
    season_usage, season_days = season()
    season_total = total(season_usage)
    lines = ["Token usage at API list price (what it would cost without a subscription):"]
    lines.extend(starmap(model_usage_line, sorted(usage.items())))
    lines.append(f"  day total: {day_total.total_tokens:,} tokens · ${day_total.cost_usd:.2f}")
    season_label = f"season so far ({season_days} day(s))"
    lines.append(f"  {season_label}: {season_total.total_tokens:,} tokens · ${season_total.cost_usd:.2f}")
    return lines
