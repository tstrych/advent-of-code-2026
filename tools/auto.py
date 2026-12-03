"""Autonomous daily run: fetch → Opus plans → Sonnet implements → verify → submit → email.

  auto.py                 today's day (AoC time, UTC-5); exits quietly outside the event
  auto.py 3               a specific day (resumes: parts already solved are skipped)
  auto.py 3 --no-submit   solve + verify only, email/print the answers it would submit

Submissions are made by THIS script, not by Claude, so the LLM can never spam AoC.
Per part: up to MAX_SUBMITS wrong answers; "too high/low" is fed back to the same Claude session.
Stuck = Claude says STUCK, the check fails, budget/turns run out, or out of submissions → email.
Config: .aoc-auto.json  {"plan_model": "claude-opus-5-5", "impl_model": "claude-sonnet-5-5", "budget_usd": 3, "last_day": 12, "smtp_env": "~/Projects/job-radar/.env"}
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import time
from pathlib import Path

from tools import aoc_api, new_day, notify
from tools.common import DEFAULT_TIMEOUT, ROOT, load_answers, run_part

CLAUDE = notify.config().get("claude_bin", str(Path.home() / ".local/bin/claude"))
MAX_SUBMITS = 3  # wrong answers per part before giving up
MAX_ROUNDS = 4  # plan→implement rounds per part (a STUCK implementer costs a round, not a submission)
ALLOWED = [
    "Read",
    "Edit",
    "Write",
    "Glob",
    "Grep",
    "Bash(uv run tools/check.py:*)",
    "Bash(uv run tools/scale.py:*)",
    "Bash(uv run tools/peek.py:*)",
    "Bash(head:*)",
    "Bash(wc:*)",
]

# Same split as at work: the strong model plans, the fast one implements. PLAN.md is the hand-off.
PLAN_CMD = {1: "/day {day}", 2: "/part2 {day}"}
IMPL_CMD = "/impl {day} {part}"
DENIED = [
    "Bash(uv add:*)",
    "Bash(uv pip:*)",
    "Bash(uv sync:*)",
    "Bash(pip:*)",
    "Bash(pip3:*)",
    "Bash(python3 -m pip:*)",
    "Bash(brew:*)",
    "Bash(npm:*)",
    "Edit(pyproject.toml)",
    "Edit(uv.lock)",
]
NEED_PKG = "NEED PACKAGE:"
RULES = (
    "You are running unattended: nobody will answer questions. Do NOT submit; the runner does. "
    "You may NOT install packages or edit pyproject.toml/uv.lock. Use the stdlib + what's in pyproject.toml. "
    f"If a package is truly required, reply starting with '{NEED_PKG} <name>: <why the available tools fail>'. "
    "Finish with one short line. If you cannot do your job trustworthily (ambiguous puzzle, plan "
    "can't fit 60s, examples won't pass), reply starting with 'STUCK:' and one sentence saying "
    "exactly where and why."
)


def log(msg: str) -> None:
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} {msg}"
    print(line, flush=True)
    (ROOT / "logs").mkdir(exist_ok=True)
    with open(ROOT / "logs" / "auto.log", "a") as f:
        f.write(line + "\n")


def claude(prompt: str, session: str | None, model: str, cfg: dict) -> dict:
    cmd = [
        CLAUDE,
        "-p",
        prompt,
        "--output-format",
        "json",
        "--model",
        model,
        "--max-budget-usd",
        str(cfg.get("budget_usd", 3)),
        "--permission-mode",
        "acceptEdits",
        "--allowedTools",
        *ALLOWED,
        "--disallowedTools",
        *DENIED,
        "--append-system-prompt",
        RULES,
    ]
    if session:
        cmd += ["--resume", session]
    try:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=cfg.get("timeout_s", 2400))
    except subprocess.TimeoutExpired:
        return {"is_error": True, "result": "claude timed out", "total_cost_usd": 0}
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        return {"is_error": True, "result": (p.stderr or p.stdout)[-500:], "total_cost_usd": 0}


def package_request(text: str) -> str:
    req = text[text.find(NEED_PKG) :] if NEED_PKG in text else text
    return (
        f"PACKAGE REQUEST: {req[len(NEED_PKG) :].strip()[:300]}  (approve: `uv add <name>` in the project, then rerun)"
    )


def solve_part(day: int, part: int, cfg: dict, submit: bool) -> dict:
    """Returns {"ok", "answer", "round", "reason", "history": [per-round lines], "cost": {"plan", "impl"}}."""
    plan_model = cfg.get("plan_model", "claude-opus-5-5")
    impl_model = cfg.get("impl_model", "claude-sonnet-5-5")
    if part == 2:
        aoc_api.cmd_puzzle(day)  # part 2 text only appears after part 1 is solved
    plan_prompt, plan_session = PLAN_CMD[part].format(day=day), None
    cost = {"plan": 0.0, "impl": 0.0}
    history: list[str] = []
    wrong = 0

    def done(ok: bool, rnd: int, reason: str = "", answer: str | None = None) -> dict:
        return {"ok": ok, "answer": answer, "round": rnd, "reason": reason, "history": history, "cost": cost}

    for rnd in range(1, MAX_ROUNDS + 1):
        # 1) PLAN (Opus) — keeps its session, so revisions build on what it already read
        log(f"day{day:02d} p{part} round {rnd}: plan ({plan_model})")
        r = claude(plan_prompt, plan_session, plan_model, cfg)
        plan_session = r.get("session_id", plan_session)
        cost["plan"] += r.get("total_cost_usd") or 0
        text = (r.get("result") or "").strip()
        if NEED_PKG in text:
            history.append(f"round {rnd}: planner requests a package: {text[:400]}")
            return done(False, rnd, package_request(text))
        if r.get("is_error") or text.startswith("STUCK"):
            history.append(f"round {rnd}: planner gave up: {text[:400]}")
            return done(False, rnd, f"Opus (planner) couldn't produce a plan: {text[:400]}")

        # 2) IMPLEMENT (Sonnet) — fresh session, only PLAN.md + code in context
        log(f"day{day:02d} p{part} round {rnd}: implement ({impl_model})")
        r = claude(IMPL_CMD.format(day=day, part=part), None, impl_model, cfg)
        cost["impl"] += r.get("total_cost_usd") or 0
        text = (r.get("result") or "").strip()
        chk = subprocess.run([sys.executable, "-m", "tools.check", str(day)], cwd=ROOT, capture_output=True, text=True)
        ans = run_part(day, part, "input.txt", DEFAULT_TIMEOUT).get("ans")
        problem = None
        missing = re.search(r"No module named '([\w.]+)'", chk.stdout + text)
        if NEED_PKG in text or missing:
            req = text if NEED_PKG in text else f"{NEED_PKG} {missing.group(1)}: solution imports it, not installed"
            history.append(f"round {rnd}: implementer requests a package: {req[:400]}")
            return done(False, rnd, package_request(req))
        if r.get("is_error") or text.startswith("STUCK"):
            problem = f"The implementer gave up: {text[:400]}"
        elif chk.returncode != 0 or not ans:
            problem = f"After implementation the check fails: {chk.stdout.strip()[:400]}"
        if problem:
            log(f"day{day:02d} p{part} {problem}")
            history.append(f"round {rnd}: {problem}")
            plan_prompt = (
                f"{problem}\nRevise the Part {part} section of days/day{day:02d}/PLAN.md so it "
                "can be implemented correctly within 60s (different algorithm if it was too slow). "
                "Planning only: do not write solution code."
            )
            continue
        if not submit:
            history.append(f"round {rnd}: answer {ans} (dry run, not submitted)")
            return done(True, rnd, answer=ans)

        # 3) SUBMIT (this script, never the model)
        while (result := aoc_api.submit(day, part, ans)).startswith("rate limited"):
            log(f"day{day:02d} p{part} {result}; sleeping 65s")
            time.sleep(65)
        log(f"day{day:02d} p{part} submitted {ans}: {result}")
        history.append(f"round {rnd}: submitted {ans} → {result}")
        if result in ("right", "already solved"):
            return done(True, rnd, answer=ans)
        if not result.startswith("rejected"):
            wrong += 1
        if wrong >= MAX_SUBMITS:
            break
        plan_prompt = (
            f"AoC rejected {ans} for part {part}: {result}. Examples pass, so the plan has a wrong "
            "assumption about the REAL input. Use tools/peek.py, re-read the puzzle, find the edge "
            f"case and revise the Part {part} section of PLAN.md. Planning only: no solution code."
        )
    if wrong >= MAX_SUBMITS:
        reason = f"{wrong} wrong answers were submitted; no round found the wrong assumption about the real input"
    else:
        reason = f"all {MAX_ROUNDS} plan→implement rounds failed; last problem: {history[-1] if history else '?'}"
    return done(False, rnd, reason)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("day", nargs="?", type=int)
    ap.add_argument("--no-submit", action="store_true")
    a = ap.parse_args()
    cfg = notify.config()
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=-5)))  # AoC unlocks at midnight UTC-5
    day = a.day or now.day
    if not a.day and (now.month != 12 or day > cfg.get("last_day", 12)):
        log("outside the event, nothing to do")
        return

    new_day.scaffold(day)
    solved = load_answers(day).get("input.txt", {})
    results: dict[int, dict] = {}
    for part in (1, 2):
        if solved.get(f"p{part}") and not a.no_submit:
            results[part] = {
                "ok": True,
                "answer": solved[f"p{part}"],
                "round": None,
                "reason": "",
                "history": ["solved in an earlier run"],
                "cost": {"plan": 0, "impl": 0},
            }
            continue
        res = results[part] = solve_part(day, part, cfg, submit=not a.no_submit)
        log(f"day{day:02d} p{part} {'OK round ' + str(res['round']) if res['ok'] else 'STUCK: ' + res['reason']}")
        if not res["ok"] or a.no_submit:
            break  # part 2 needs part 1 accepted
    email(day, results, cfg, dry=a.no_submit)


def email(day: int, results: dict[int, dict], cfg: dict, dry: bool) -> None:
    total = sum(r["cost"]["plan"] + r["cost"]["impl"] for r in results.values())
    lines = []
    for part, r in results.items():
        when = f"round {r['round']} of {MAX_ROUNDS}" if r["round"] else "earlier run"
        if r["ok"]:
            lines.append(f"Part {part}: SOLVED in {when}: answer {r['answer']}")
        else:
            lines.append(f"Part {part}: STUCK in {when}\n  Reason: {r['reason']}")
        lines += [f"  - {h}" for h in r["history"]]
        lines.append(f"  cost: plan (Opus) ${r['cost']['plan']:.2f} + implement (Sonnet) ${r['cost']['impl']:.2f}\n")
    failed = [p for p, r in results.items() if not r["ok"]]
    rounds = ", ".join(f"p{p} round {r['round']}" for p, r in results.items() if r["ok"] and r["round"])
    if failed:
        p = failed[0]
        reason = results[p]["reason"]
        if reason.startswith("PACKAGE REQUEST"):
            subject = f"AoC {aoc_api.YEAR} day {day} part {p}: needs a package: {reason[17:80]}"
        else:
            subject = f"AoC {aoc_api.YEAR} day {day} part {p}: STUCK: {reason[:70]}"
        lines.append(f"Resume manually: cd {ROOT} && claude, then " + (f"/day {day}" if p == 1 else f"/part2 {day}"))
    elif dry:
        subject = f"AoC day {day}: dry run OK ({rounds})"
    else:
        subject = f"AoC {aoc_api.YEAR} day {day}: solved ⭐⭐ ({rounds})"
    lines.append(
        f"Total ${total:.2f} · models: {cfg.get('plan_model', 'claude-opus-5-5')} → "
        f"{cfg.get('impl_model', 'claude-sonnet-5-5')}"
    )
    notify.send(subject, "\n".join(lines))
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
