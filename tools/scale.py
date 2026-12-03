"""Empirical complexity: time a part at growing sizes, fit t ~ n^k, extrapolate to the real size.

  scale.py DAY PART --kw steps=1000,2000,4000,8000 --target 1000000000
      the part function must accept that keyword, e.g. def part2(data, steps=10**9)
  scale.py DAY PART --lines 50,100,200,400 [--target 1000]
      truncates the input to the first N lines (default target = full line count)

Prints ONE line. Exit 1 if the extrapolated time exceeds the budget.
"""

from __future__ import annotations

import argparse
import math
import sys

from tools.common import DEFAULT_TIMEOUT, day_dir, run_part


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("day", type=int)
    ap.add_argument("part", type=int)
    ap.add_argument("--kw", help="name=v1,v2,v3")
    ap.add_argument("--lines", help="n1,n2,n3")
    ap.add_argument("--target", type=float)
    ap.add_argument("--file", default="input.txt")
    ap.add_argument("--budget", type=float, default=DEFAULT_TIMEOUT)
    a = ap.parse_args()
    if bool(a.kw) == bool(a.lines):
        ap.error("use exactly one of --kw or --lines")

    if a.kw:
        name, vals = a.kw.split("=", 1)
        sizes = [int(float(v)) for v in vals.split(",")]
        runs = lambda n: run_part(a.day, a.part, a.file, a.budget, kw=[f"{name}={n}"])  # noqa: E731
        label = name
    else:
        sizes = [int(v) for v in a.lines.split(",")]
        runs = lambda n: run_part(a.day, a.part, a.file, a.budget, lines=n)  # noqa: E731
        label = "lines"
        if a.target is None:
            a.target = len((day_dir(a.day) / a.file).read_text().strip("\n").split("\n"))

    pts, out = [], []
    for n in sizes:
        r = runs(n)
        if "timeout" in r:
            out.append(f"{n}:>{a.budget:g}s")
            break
        if "err" in r:
            print(f"scale ERR at {label}={n}: {r['err']}")
            sys.exit(1)
        pts.append((n, max(r["t"], 1e-6)))
        out.append(f"{n}:{r['t']:.3f}s")

    usable = [(n, t) for n, t in pts if t >= 0.005]  # below ~5ms it's noise
    msg = f"{label} " + " ".join(out)
    if len(usable) < 2:
        print(msg + " | too fast to fit — use bigger sizes" + ("" if pts else " (or it's already too slow)"))
        sys.exit(0 if len(pts) == len(sizes) else 1)

    xs = [math.log(n) for n, _ in usable]
    ys = [math.log(t) for _, t in usable]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    k = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / sum((x - mx) ** 2 for x in xs)
    slopes = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(len(xs) - 1)]
    msg += f" | ~O(n^{k:.1f})"
    if len(slopes) >= 2 and slopes[-1] > max(1.5, slopes[0] * 1.5):
        msg += " ACCELERATING (exponential/state blow-up?)"

    ok = len(pts) == len(sizes)
    if a.target:
        n_last, t_last = usable[-1]
        est = t_last * (a.target / n_last) ** k
        ok = ok and est <= a.budget
        msg += (
            f" | at {label}={a.target:.3g}: ~{fmt(est)} {'OK' if est <= a.budget else 'OVER BUDGET → change algorithm'}"
        )
    print(msg)
    sys.exit(0 if ok else 1)


def fmt(s: float) -> str:
    for unit, div in (("y", 31536000), ("d", 86400), ("h", 3600), ("m", 60)):
        if s >= div:
            return f"{s / div:.1f}{unit}"
    return f"{s:.2f}s"


if __name__ == "__main__":
    main()
