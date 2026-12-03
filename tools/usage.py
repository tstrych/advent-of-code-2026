"""Token usage and API list-price cost per model, read from `claude -p --output-format json`.

The CLI reports `modelUsage` per model with `costBasis: "list"`: the pay-as-you-go API price,
which is what a day would cost without a subscription. Every day's usage is appended to
logs/usage.jsonl so the email can show the season total as well.
"""

from __future__ import annotations

import datetime as dt
import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from itertools import starmap

from tools.common import ROOT

USAGE_LOG = ROOT / "logs" / "usage.jsonl"
MODEL_COLUMN_WIDTH = 18

type Usage = dict[str, ModelUsage]


def _number(raw: dict[str, object], key: str) -> float:
    amount = raw.get(key)
    return float(amount) if isinstance(amount, int | float) else 0


@dataclass(frozen=True)
class ModelUsage:
    """Tokens one model used and their API list-price cost."""

    input_tokens: int = 0
    output_tokens: int = 0
    cache_write_tokens: int = 0
    cache_read_tokens: int = 0
    cost_usd: float = 0

    @classmethod
    def from_cli(cls, raw: object) -> ModelUsage:
        """Build from one `modelUsage` entry of the CLI's JSON output."""
        if not isinstance(raw, dict):
            return cls()
        return cls(
            input_tokens=int(_number(raw, "inputTokens")),
            output_tokens=int(_number(raw, "outputTokens")),
            cache_write_tokens=int(_number(raw, "cacheCreationInputTokens")),
            cache_read_tokens=int(_number(raw, "cacheReadInputTokens")),
            cost_usd=_number(raw, "costUSD"),
        )

    @classmethod
    def from_log(cls, raw: object) -> ModelUsage:
        """Build from an entry written by `record`."""
        if not isinstance(raw, dict):
            return cls()
        return cls(
            input_tokens=int(_number(raw, "input_tokens")),
            output_tokens=int(_number(raw, "output_tokens")),
            cache_write_tokens=int(_number(raw, "cache_write_tokens")),
            cache_read_tokens=int(_number(raw, "cache_read_tokens")),
            cost_usd=_number(raw, "cost_usd"),
        )

    @property
    def total_tokens(self) -> int:
        """All tokens, cached or not."""
        return self.input_tokens + self.output_tokens + self.cache_write_tokens + self.cache_read_tokens

    def plus(self, other: ModelUsage) -> ModelUsage:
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
    return {str(model): ModelUsage.from_cli(entry) for model, entry in per_model.items()}


def merge(first: Usage, second: Usage) -> Usage:
    """Per-model sum of two usages."""
    merged = dict(first)
    for model, extra in second.items():
        merged[model] = merged.get(model, ModelUsage()).plus(extra)
    return merged


def combine(usages: Iterable[Usage]) -> Usage:
    """Per-model sum of any number of usages."""
    combined: Usage = {}
    for one_usage in usages:
        combined = merge(combined, one_usage)
    return combined


def _from_log_models(models: dict[str, object]) -> Usage:
    return {model: ModelUsage.from_log(raw) for model, raw in models.items()}


def total(usage: Usage) -> ModelUsage:
    """All models summed."""
    summed = ModelUsage()
    for model_usage in usage.values():
        summed = summed.plus(model_usage)
    return summed


def record(day: int, usage: Usage) -> None:
    """Append one day's usage to logs/usage.jsonl."""
    USAGE_LOG.parent.mkdir(exist_ok=True)
    entry = {
        "day": day,
        "at": dt.datetime.now().isoformat(timespec="seconds"),
        "models": {model: asdict(model_usage) for model, model_usage in usage.items()},
    }
    with USAGE_LOG.open("a") as log_file:
        log_file.write(f"{json.dumps(entry)}\n")


def season() -> tuple[Usage, int]:
    """Usage summed over every recorded run, and the number of distinct days."""
    if not USAGE_LOG.exists():
        return {}, 0
    summed: Usage = {}
    days: set[int] = set()
    for line in USAGE_LOG.read_text().splitlines():
        entry = json.loads(line)
        days.add(int(entry["day"]))
        summed = merge(summed, _from_log_models(entry.get("models", {})))
    return summed, len(days)


def describe(model: str, model_usage: ModelUsage) -> str:
    """One email line: token breakdown and list-price cost for a model."""
    return (
        f"  {model:<{MODEL_COLUMN_WIDTH}} input {model_usage.input_tokens:,} · output {model_usage.output_tokens:,}"
        f" · cache write {model_usage.cache_write_tokens:,} · cache read {model_usage.cache_read_tokens:,}"
        f" = {model_usage.total_tokens:,} tokens · ${model_usage.cost_usd:.2f}"
    )


def report_lines(usage: Usage) -> list[str]:
    """Email section: per-model lines, the day total and the season total so far."""
    day_total = total(usage)
    season_usage, season_days = season()
    season_total = total(season_usage)
    lines = ["Token usage at API list price (what it would cost without a subscription):"]
    lines.extend(starmap(describe, sorted(usage.items())))
    lines.append(f"  day total: {day_total.total_tokens:,} tokens · ${day_total.cost_usd:.2f}")
    season_label = f"season so far ({season_days} day(s))"
    lines.append(f"  {season_label}: {season_total.total_tokens:,} tokens · ${season_total.cost_usd:.2f}")
    return lines
