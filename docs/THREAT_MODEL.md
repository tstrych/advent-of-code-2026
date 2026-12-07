# Threat model

What this repository has worth protecting, what can go wrong with it, what stops it, and which test or tool
shows that the safeguard is in place. A safeguard without a test or a tool listed here is a gap, and the gaps are
listed at the end.

The setting: a Mac runs `advent-of-code-nightly` every night unattended. Claude Code agents read the puzzle, write code, tests
and reports in `days/dayNN/`, a script submits answers to adventofcode.com, sends an e-mail and pushes a
`day/NN-<timestamp>` branch with a pull request. GitHub Actions run the gate and a Claude reviewer on that pull
request and merge it when both pass.

## Assets

| Asset | Where it lives | Who can use it |
|---|---|---|
| Advent of Code session cookie | macOS Keychain (`advent-of-code-session`), read by `tools/website/cookie.py`; optionally `ADVENT_OF_CODE_WEBSITE__SESSION` in the git-ignored `.env` | the submit/fetch script on the Mac |
| SMTP credentials and recipients | git-ignored `.env` or an env file outside the repo (`ADVENT_OF_CODE_MAIL__ENV_FILE`), held as `SecretStr` | `tools/ops/notify.py` |
| Claude OAuth token | GitHub Actions secret `CLAUDE_CODE_OAUTH_TOKEN`; locally the user's Claude Code login | `claude-code-action` in `review.yml` / `audit.yml`; `advent-of-code-nightly` |
| The repository | GitHub, branch `master`, merged automatically from `day/*` pull requests | the owner, CI with `GITHUB_TOKEN` |
| Puzzle text and inputs (Advent of Code's, not ours) | `days/dayNN/input/` (git-ignored) | the agents on the Mac |

## Threats, mitigations and proof

### 1. A secret leaks into a commit, an e-mail archive, a log or a pull-request body

- **Commits**: `advent-of-code-secret-guard` runs on every commit (prek) and before every automatic publish
  (`commit_and_open_pull_request` unstages and stops on any finding). It blocks this machine's real secret values
  (cookie, SMTP user/password, recipients, git e-mail), secret-shaped text (hex tokens, private keys,
  `password=`-style assignments), home paths and personal e-mail addresses, and forbidden paths (`.env`,
  `*.key`, `logs/`, hook state). gitleaks scans staged changes on commit and the whole history on push and in CI.
  Proof: `tests/tools/test_guard.py` (each rule fed through a fake git index, fixtures cannot opt out of real
  secrets), `.pre-commit-config.yaml` (`advent-of-code-secret-guard`, `gitleaks-staged`, `gitleaks-history`), `.github/workflows/gate.yml`.
- **E-mail archive and pull-request body**: the archived e-mail (`output/emails/*.md`) has home paths scrubbed and
  no sender or recipient; it is committed in the same guarded commit, and the pull-request body is that same file.
  Proof: `tests/tools/test_text.py` (`scrub`), `tests/tools/test_guard.py`.
- **Logs**: `logs/` and `.claude/hook-state.json` are git-ignored and forbidden paths of the guard. The SMTP
  password is a `SecretStr`, so it never shows in a settings dump. Proof: `tests/tools/test_guard.py`
  (`test_forbidden_file`, env-file cases).
- **Secrets in chat or code**: `CLAUDE.md` forbids it; the cookie is only read from the Keychain.

### 2. Puzzle text or inputs are redistributed

- `days/*/input/` is git-ignored and a forbidden path of the guard; tests read puzzle files only through the
  `day_files` fixture, which skips when they are absent (as on CI).
- A plan, agent log, e-mail, day test or solution may not copy 120 or more characters of its day's `puzzle.md`
  (whitespace collapsed, so re-wrapping does not hide it); the guard checks this on every commit while the
  puzzle is present.
- Proof: `tests/publishing/test_puzzle_quotes.py` (the committed day files are scanned against the real puzzles,
  a re-wrapped quote is planted and blocked), `tests/tools/test_guard.py` (`test_forbidden_file`).

### 3. Prompt injection into the unattended agent (through puzzle text) or the CI reviewer (through PR content)

- **Unattended agent**: runs headless with an allowlist of tools: Read/Edit/Write/Glob/Grep and only
  `uv run advent-of-code-check/scale/peek/explore/lint/test`, `head`, `wc`. No git, no network tools, no `advent-of-code-site submit`, no
  `advent-of-code-publish`; package managers and `pyproject.toml` / `uv.lock` edits are denied. Submitting, committing and
  pushing are done by the runner, never by the agent, and only after the gate, the tests and a review passed.
  The reviewer of the day's diff is a separate session that may only read. Proof:
  `tests/publishing/test_agent_limits.py` (allowlist, denied tools, read-only reviewer),
  `tests/pipeline/test_publish_gate.py` and `tests/pipeline/review/test_publish.py` (a red suite or an open
  review is never published).
- **CI reviewer and fixer**: never run on pull requests from forks; the review prompt says PR text, commit
  messages and files are data, not instructions; the reviewer may only read and comment; the fixer is limited to
  two `review-fix:` commits, checks out the decision scripts from the base commit, and may not touch
  `pyproject.toml`, `uv.lock`, `.github/` or puzzle inputs. A day PR merges only when the gate is green and the
  latest verdict is `REVIEW: CLEAN <sha>` for the PR's current head commit (a verdict on an older commit is
  ignored). Proof: `tests/publishing/test_agent_limits.py` (fork guard on every Claude
  job, data-not-instructions, no write tools for the reviewer), `.github/scripts/merge-day.sh`.

### 4. Supply chain: a malicious or vulnerable dependency or action

- `uv.lock` pins every package with sha256 hashes; `uv lock --check` runs on every commit and CI installs with
  `uv sync --locked`. pip-audit runs on every push and in CI. GitHub Actions are pinned by commit SHA.
- The agents cannot install anything (denied tools); a needed package becomes a `NEED PACKAGE` e-mail for a human.
- deptry refuses imports of undeclared packages; every dev dependency must be wired or documented.
- Proof: `.pre-commit-config.yaml` (`uv-lock`, `pip-audit`), `tests/publishing/test_agent_limits.py`
  (installs denied), `tests/pipeline/test_package_request.py`, `tests/lint/test_gate_canaries.py` (the deptry
  canary), `tests/lint/test_dev_dependencies.py`.

### 5. Runaway cost

- Every headless Claude run carries `--max-budget-usd` (`ADVENT_OF_CODE_PIPELINE__BUDGET_USD`) and a wall-clock timeout;
  rounds are capped (4 solve rounds, 2 test-fix rounds, 2 review-fix rounds locally and in CI); CI jobs have
  `timeout-minutes` and the reviewer `--max-turns 30`. Cost per role and model is in every e-mail.
- Proof: `tests/publishing/test_agent_limits.py` (`test_every_run_is_capped_in_dollars`),
  `tests/pipeline/review/test_loop.py` (findings left after the rounds stay open instead of looping),
  `tests/pipeline/test_role_split.py` (cost reported per role).

### 6. The bot spams or abuses adventofcode.com

- The nightly run starts 23.5 hours after a puzzle unlocks, so it never competes with people, and only runs
  inside the event. Answers are submitted by the script only after `advent-of-code-check` passed on the examples; a guess
  already ruled out by an earlier verdict (same answer, or above a "too high" / below a "too low") is refused
  locally; at most 3 wrong submissions per part; a rate-limit reply makes the runner wait. Requests carry a
  configurable User-Agent (`ADVENT_OF_CODE_WEBSITE__USER_AGENT`) so Advent of Code can identify the client.
- Proof: `tests/pipeline/test_target_day.py` (grace period, nothing outside the event),
  `tests/tools/test_attempts_and_usage.py` (`test_refuses_doomed_guesses`), `tests/tools/test_parsers_fuzz.py`
  (any reply page maps to a known verdict, including rate limited).

## Known gaps

- The cap of 3 wrong submissions per part (`solver.py`, `max_submits`) and the rate-limit sleep have no test of
  their own; they are only exercised by real runs.
- The Claude Code permission model (tool allowlist, edits outside the project) is trusted as documented; the
  tests check that the flags are passed, not that the CLI enforces them.
- `CLAUDE_CODE_OAUTH_TOKEN` protection relies on GitHub's secret handling and the fork guard; a compromised
  owner account is out of scope.
