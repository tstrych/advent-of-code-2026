# Advent of Code 2026: vibe-coded, verified cheaply

One folder per day (`days/dayNN/`), one shared system: `CLAUDE.md` (the plan + complexity rules),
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

## Unattended use (`tools/auto.py`)
Every morning at 06:05 (= 00:05 AoC time), per part, up to 4 rounds of:
Opus plans → Sonnet implements → `check.py` verifies (< 60s) → the script submits.
A STUCK implementer, a failing check or a wrong answer ("too high/low") goes back to Opus to revise
the plan in the next round (max 3 wrong submissions per part).
Email: **solved, with the round each part was solved in**, or **STUCK, with the reason and a
per-round history** (what failed in each round, each submitted answer and its verdict, cost per model).

### One-time setup
1. **AoC session cookie**: adventofcode.com → DevTools → Application → Cookies → `session`.
   `security add-generic-password -s aoc-session -a aoc -w '<cookie>'`
2. **Email**: reuses the job-radar bot Gmail (`SMTP_*` + `MAIL_TO` from `~/Projects/job-radar/.env`,
   path set by `"smtp_env"` in `.aoc-auto.json`). Optional `"email"` there overrides the recipient.
3. Runtime limit: every part must finish in < 60s on the real input (`DEFAULT_TIMEOUT` in `tools/common.py`).
4. Test: `uv run tools/notify.py "AoC test" "hello"`, then `uv run tools/auto.py 1 --no-submit`
5. Schedule:
   `cp tools/launchd/com.aoc.auto.plist ~/Library/LaunchAgents/ && launchctl load ~/Library/LaunchAgents/com.aoc.auto.plist`
   Unschedule: `launchctl unload ~/Library/LaunchAgents/com.aoc.auto.plist`

Settings: `.aoc-auto.json` (`plan_model`, `impl_model`, $ budget per Claude run, last day). Log: `logs/auto.log`.

## Manual tools
| command | what |
|---|---|
| `tools/check.py N [--examples] [--diff] / --all` | one-line verification + regression |
| `tools/scale.py N P --kw steps=1e3,2e3,4e3 --target 1e9` | fit O(n^k), extrapolate runtime |
| `tools/peek.py N` | input stats without dumping it |
| `tools/aoc_api.py input/puzzle/submit N [P ANS]` | AoC I/O; submit refuses known-bad guesses |

Inputs, puzzle text and attempts are git-ignored (AoC asks that they aren't redistributed).
