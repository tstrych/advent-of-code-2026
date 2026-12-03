"""The one verification command. Prints ONE line per day; exit 1 on any failure.

  check.py 5                 example + real input + regression for day 5
  check.py 5 --examples      examples only (fast; used after every edit)
  check.py 5 --diff          also brute-vs-fast on random small inputs
  check.py --all             regression over every day
  check.py 5 -v              also show passing items

Statuses: ok | FAIL got X want Y | TODO (returned None) | SLOW >Ns | ERR msg
Real-input answers without a recorded answer are shown as `=X?` (unverified, not a failure).
"""

from __future__ import annotations

import argparse
import sys

from tools.common import DAYS, DEFAULT_TIMEOUT, day_dir, load_answers, run_part


def check_day(day: int, examples_only: bool, diff: bool, timeout: float, verbose: bool) -> bool:
    d = day_dir(day)
    if not (d / "solution.py").exists():
        print(f"day{day:02d} missing")
        return False
    answers = load_answers(day)
    items, ok = [], True
    for fname, exp in answers.items():
        is_input = fname == "input.txt"
        if is_input and examples_only:
            continue
        if not (d / fname).exists() or not (d / fname).read_text().strip():
            continue
        label = "in" if is_input else fname.removesuffix(".txt").replace("example", "ex")
        for part in (1, 2):
            want = exp.get(f"p{part}")
            if want is None and not is_input:
                continue  # no expectation for this example/part
            r = run_part(day, part, fname, timeout if is_input else min(timeout, 10))
            tag = f"{label}.p{part}"
            if "timeout" in r:
                items.append(f"{tag} SLOW >{timeout:g}s")
                ok = False
            elif "err" in r:
                items.append(f"{tag} ERR {r['err']}")
                ok = False
            elif r["ans"] is None:
                if verbose or want is not None:
                    items.append(f"{tag} TODO")
            elif want is None:
                items.append(f"{tag}={r['ans']}? {r['t']:.2f}s")
            elif str(want) != r["ans"]:
                items.append(f"{tag} FAIL got {r['ans']} want {want}")
                ok = False
            elif verbose or is_input:
                items.append(f"{tag} ok {r['t']:.2f}s")
    if diff:
        for part in (1, 2):
            r = run_part(day, part, "-", 60, mode="diff")
            if r.get("ans") == "MISMATCH":
                items.append(f"diff.p{part} {r['note']}")
                ok = False
            elif r.get("ans") == "ok":
                items.append(f"diff.p{part} ok")
            elif "err" in r:
                items.append(f"diff.p{part} ERR {r['err']}")
                ok = False
    print(f"day{day:02d} {'PASS' if ok else 'FAIL'}" + (" | " + " | ".join(items) if items else ""))
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("days", nargs="*", type=int)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--examples", action="store_true")
    ap.add_argument("--diff", action="store_true")
    ap.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args()
    days = a.days or ([int(p.name[3:]) for p in sorted(DAYS.glob("day[0-9][0-9]"))] if a.all else [])
    if not days:
        ap.error("give a day or --all")
    results = [check_day(d, a.examples, a.diff, a.timeout, a.verbose) for d in days]
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
