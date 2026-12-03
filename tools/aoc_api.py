"""Talk to adventofcode.com (input, puzzle text, submit).

  aoc input DAY                   -> days/dayNN/input.txt (cached, fetched once)
  aoc puzzle DAY                 -> days/dayNN/puzzle.md (re-fetch after part 1 to get part 2)
  aoc submit DAY PART ANS       -> right / too high / too low / wait; remembers bad guesses

Auth: env AOC_SESSION or file ~/.config/aoc/session (the `session` cookie value).
Year: env AOC_YEAR (default 2026). AoC asks automated tools to identify themselves:
set AOC_USER_AGENT, e.g. "github.com/<you>/aoc by <your contact>".
Inputs and puzzle text must not be committed publicly (both are .gitignored).
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

from tools.common import day_dir, load_answers, save_answers

YEAR = int(os.environ.get("AOC_YEAR", "2026"))
UA = os.environ.get("AOC_USER_AGENT", "personal-aoc-helper (python urllib)")


def find_session() -> str | None:
    """AoC session cookie from env AOC_SESSION, ~/.config/aoc/session, or Keychain item 'aoc-session'."""
    from_env = os.environ.get("AOC_SESSION")
    if from_env:
        return from_env
    cookie_file = Path.home() / ".config" / "aoc" / "session"
    if cookie_file.exists():
        return cookie_file.read_text().strip() or None
    return keychain("aoc-session")


def session() -> str:
    cookie = find_session()
    if cookie is None:
        sys.exit("no AoC session: set AOC_SESSION, ~/.config/aoc/session, or keychain item 'aoc-session'")
    return cookie


def keychain(service: str) -> str | None:
    import subprocess

    p = subprocess.run(["security", "find-generic-password", "-s", service, "-w"], capture_output=True, text=True)
    return p.stdout.strip() or None if p.returncode == 0 else None


def request(path: str, data: dict | None = None) -> str:
    req = urllib.request.Request(
        f"https://adventofcode.com/{YEAR}/{path}",
        data=urllib.parse.urlencode(data).encode() if data else None,
        headers={"Cookie": f"session={session()}", "User-Agent": UA},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode()


class Article2Md(HTMLParser):
    """Minimal <article> -> markdown. Keeps <pre> blocks (examples) and <em> (often the expected answer)."""

    def __init__(self):
        super().__init__()
        self.out, self.depth, self.pre = [], 0, False

    def handle_starttag(self, tag, attrs):
        if tag == "article":
            self.depth += 1
        if not self.depth:
            return
        self.out.append(
            {"h2": "\n## ", "p": "\n", "li": "\n- ", "em": "**", "pre": "\n```\n", "code": "" if self.pre else "`"}.get(
                tag, ""
            )
        )
        self.pre |= tag == "pre"

    def handle_endtag(self, tag):
        if not self.depth:
            return
        if tag == "pre":
            self.pre = False
        self.out.append(
            {"h2": "\n", "p": "\n", "em": "**", "pre": "```\n", "code": "" if self.pre or tag != "code" else "`"}.get(
                tag, ""
            )
        )
        if tag == "article":
            self.depth -= 1

    def handle_data(self, data):
        if self.depth:
            self.out.append(data)


def cmd_input(day: int):
    p = day_dir(day) / "input.txt"
    if p.exists() and p.read_text().strip():
        print(f"cached {p.relative_to(day_dir(day).parent.parent)}")
        return
    p.write_text(request(f"day/{day}/input"))
    print(f"saved input ({len(p.read_text())} chars) — use tools/peek.py {day}, don't cat it")


def cmd_puzzle(day: int):
    html = request(f"day/{day}")
    conv = Article2Md()
    conv.feed(html)
    md = re.sub(r"\n{3,}", "\n\n", "".join(conv.out)).strip() + "\n"
    (day_dir(day) / "puzzle.md").write_text(md)
    parts = md.count("\n## ") + md.startswith("## ")
    print(f"saved puzzle.md ({parts} part{'s' if parts > 1 else ''}, ~{len(md) // 4} tokens)")


def submit(day: int, part: int, ans: str) -> str:
    """Returns: right | too high | too low | wrong | already solved | rejected: ... | rate limited: ..."""
    d = day_dir(day)
    log_p = d / "attempts.json"
    log = json.loads(log_p.read_text()) if log_p.exists() else []
    mine = [x for x in log if x["part"] == part]
    # Refuse guesses we already know are wrong (saves a lockout minute).
    for x in mine:
        if x["answer"] == ans:
            return f"rejected: already tried {ans} ({x['result']})"
        if ans.lstrip("-").isdigit() and x["answer"].lstrip("-").isdigit():
            a, b = int(ans), int(x["answer"])
            if (x["result"] == "too high" and a >= b) or (x["result"] == "too low" and a <= b):
                return f"rejected: {ans} impossible, {x['answer']} was {x['result']}"
    html = request(f"day/{day}/answer", {"level": part, "answer": ans})
    m = re.search(r"<article>(.*?)</article>", html, re.DOTALL)
    text = re.sub(r"<[^>]+>", "", m.group(1)) if m else html
    if "answer too recently" in text:
        wait = re.search(r"You have (.*?) left", text)
        return f"rate limited: {wait.group(1) if wait else '?'}"
    if "That's the right answer" in text:
        result = "right"
    elif "too high" in text:
        result = "too high"
    elif "too low" in text:
        result = "too low"
    elif "Did you already complete it" in text:
        result = "already solved"
    else:
        result = "wrong"
    log.append({"part": part, "answer": ans, "result": result, "at": time.strftime("%Y-%m-%d %H:%M:%S")})
    log_p.write_text(json.dumps(log, indent=1) + "\n")
    if result == "right":
        a = load_answers(day)
        a.setdefault("input.txt", {})[f"p{part}"] = ans
        save_answers(day, a)  # becomes a regression test
    return result


def cmd_submit(day: int, part: int, ans: str):
    n = (
        sum(1 for x in json.loads((day_dir(day) / "attempts.json").read_text()) if x["part"] == part)
        if (day_dir(day) / "attempts.json").exists()
        else 0
    )
    print(f"day{day:02d} p{part} {ans}: {submit(day, part, ans)} (previous attempts: {n})")


def main() -> None:
    """CLI entry point: aoc input|puzzle DAY, aoc submit DAY PART ANSWER."""
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    cmd, day = sys.argv[1], int(sys.argv[2])
    day_dir(day).mkdir(parents=True, exist_ok=True)
    if cmd == "input":
        cmd_input(day)
    elif cmd == "puzzle":
        cmd_puzzle(day)
    elif cmd == "submit":
        cmd_submit(day, int(sys.argv[3]), sys.argv[4])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
