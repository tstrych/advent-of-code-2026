"""Low-level runner (used by check/scale). Prints one JSON line.

run.py DAY PART FILE [--kw name=value ...] [--lines N] [--mode run|diff]
mode=diff: needs gen(rng)->text and bruteN(data) in solution.py; FILE is ignored,
           runs 200 random small cases, reports the first mismatch.
"""

from __future__ import annotations

import argparse
import importlib
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.setrecursionlimit(100_000)


def num(v: str):
    try:
        f = float(v)
        return int(f) if f.is_integer() else f
    except ValueError:
        return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("day", type=int)
    ap.add_argument("part", type=int)
    ap.add_argument("file")
    ap.add_argument("--kw", action="append", default=[])
    ap.add_argument("--lines", type=int)
    ap.add_argument("--mode", default="run")
    ap.add_argument("--cases", type=int, default=200)
    a = ap.parse_args()

    d = ROOT / "days" / f"day{a.day:02d}"
    # A real package module (installed editable by uv), so process-pool workers can re-import it.
    mod = importlib.import_module(f"days.day{a.day:02d}.solution")
    fn = getattr(mod, f"part{a.part}")
    kw = {k: num(v) for k, v in (x.split("=", 1) for x in a.kw)}

    if a.mode == "diff":
        brute = getattr(mod, f"brute{a.part}", None)
        gen = getattr(mod, "gen", None)
        if not (brute and gen):
            print(json.dumps({"ans": None, "t": 0, "note": f"no gen/brute{a.part}"}))
            return
        rng = random.Random(1)
        t0 = time.perf_counter()
        for i in range(a.cases):
            text = gen(rng)
            fast, slow = fn(mod.parse(text), **kw), brute(mod.parse(text), **kw)
            if str(fast) != str(slow):
                print(
                    json.dumps(
                        {"ans": "MISMATCH", "t": 0, "note": f"case {i}: fast={fast} brute={slow} input={text!r}"[:400]}
                    )
                )
                return
        print(json.dumps({"ans": "ok", "t": time.perf_counter() - t0, "note": f"{a.cases} cases"}))
        return

    text = (d / a.file).read_text()
    if a.lines:
        text = "\n".join(text.strip("\n").split("\n")[: a.lines]) + "\n"
    t0 = time.perf_counter()
    ans = fn(mod.parse(text), **kw)
    t = time.perf_counter() - t0
    print(json.dumps({"ans": None if ans is None else str(ans), "t": t}))


if __name__ == "__main__":
    main()
