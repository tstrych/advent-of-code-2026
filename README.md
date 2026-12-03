# Advent of Code 2026: vibe-coded, verified cheaply

One folder per day (`days/dayNN/` with `input/` (private), `solution/` (code), `output/` (plan, agent log,
answers, attempts, archived e-mails)), one shared system: `CLAUDE.md` (the plan + complexity rules),
`tools/` (verification), `.claude/` (hooks + slash commands).

Python: uv project pinned to 3.15 (`uv sync` once; everything runs via `uv run`).
Models: **Opus 5.5 plans, Sonnet 5.5 implements**. `PLAN.md` is the hand-off, so Sonnet starts with a small context.

## Interactive use
```
claude            # in this folder
/day 4            # Opus: scaffold, fetch, example test, PLAN.md (part 1)
/impl 4 1         # Sonnet: implement part 1 from the plan
/part2 4          # Opus: complexity-first plan for part 2
/impl 4 2         # Sonnet: implement part 2
/retro 4 $0.40 cmd
```

## Code quality (`uv run aoc-lint [paths]`)
ruff (PEP 8 + validity + bug patterns + complexity ≤ 10, auto-format/fix) · mypy --strict (type validity) ·
wemake-python-styleguide (readability and design). Silent auto-fixes first, then one line per remaining issue.
The Stop hook runs it on the day being solved, so every solution is typed, readable and PEP 8.

## Unattended use (`aoc-auto`)
Every night at 05:30 CET (= 23:30 AoC time, after people had 23.5 hours), per part, up to 4 rounds of:
Opus plans → Sonnet implements → `aoc-check` verifies (< 60s) → the script submits.
A STUCK implementer, a failing check or a wrong answer ("too high/low") goes back to Opus to revise
the plan in the next round (max 3 wrong submissions per part).
Email: **solved, with the round each part was solved in**, or **STUCK, with the reason and a
per-round history** (what failed in each round, each submitted answer and its verdict, cost per model).

### One-time setup
1. **AoC session cookie** (Chrome): adventofcode.com, logged in → ⌥⌘I → Application → Storage → Cookies →
   `https://adventofcode.com` → copy the `session` value. Then in Terminal (hidden prompt, not in shell history):
   `security add-generic-password -U -s aoc-session -a aoc -w`
2. **Email**: any SMTP account, e.g. a Gmail bot with an app password: `SMTP_HOST/PORT/USER/PASSWORD`
   + `MAIL_TO` in a dotenv file outside the repo, path set by `"smtp_env"` in `.aoc-auto.json`). Optional `"email"` there overrides the recipient.
3. Runtime limit: every part must finish in < 60s on the real input (`DEFAULT_TIMEOUT` in `tools/common.py`).
4. Test: `uv run aoc-notify "AoC test" "hello"`, then `uv run aoc-auto 1 --no-submit`
5. Schedule: `uv run aoc-schedule install` (daily 05:30 CET = 23:30 AoC time, so people get 23.5 hours
   before the bot solves the day), `uv run aoc-schedule status`,
   `uv run aoc-schedule uninstall`. The Mac must be awake (on power, lid open or clamshell) and you logged in;
   a locked screen is fine. A run missed while asleep starts on wake.

Settings: `.aoc-auto.json` (`plan_model`, `impl_model`, $ budget per Claude run, last day). Log: `logs/auto.log`.

## Manual tools
| command | what |
|---|---|
| `aoc-check N [--examples] [--diff] / --all` | one-line verification + regression |
| `aoc-scale N P --kw steps=1e3,2e3,4e3 --target 1e9` | fit O(n^k), extrapolate runtime |
| `aoc-peek N` | input stats without dumping it |
| `aoc input/puzzle/submit N [P ANS]` | AoC I/O; submit refuses known-bad guesses |

Inputs, puzzle text and attempts are git-ignored (AoC asks that they aren't redistributed).
