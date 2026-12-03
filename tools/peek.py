"""Describe an input WITHOUT dumping it (token-cheap 'dynamic exploration').

peek.py DAY [FILE]     default FILE = input.txt
"""

from __future__ import annotations

import re
import sys
from collections import Counter

from tools.common import day_dir


def main():
    day = int(sys.argv[1])
    fname = sys.argv[2] if len(sys.argv) > 2 else "input.txt"
    text = (day_dir(day) / fname).read_text()
    ls = text.strip("\n").split("\n")
    blocks = text.strip("\n").split("\n\n")
    lens = [len(x) for x in ls]
    nums = [int(x) for x in re.findall(r"-?\d+", text)]
    chars = Counter(c for c in text if c != "\n")

    print(f"{fname}: {len(text)} chars, {len(ls)} lines, {len(blocks)} blank-line blocks")
    print(f"line length: min {min(lens)} max {max(lens)}" + ("  (uniform → grid?)" if min(lens) == max(lens) else ""))
    if len(blocks) > 1:
        print("block sizes (lines):", [b.count("\n") + 1 for b in blocks][:12])
    if nums:
        print(
            f"ints: count {len(nums)}, min {min(nums)}, max {max(nums)}, per line max {max(len(re.findall(r'-?\d+', x)) for x in ls)}"
        )
    print("charset:", "".join(sorted(chars))[:80] if len(chars) < 40 else f"{len(chars)} distinct")
    if len(chars) <= 12:
        print("char counts:", dict(chars.most_common()))
    print("first line:", ls[0][:120])
    print("last line: ", ls[-1][:120])


if __name__ == "__main__":
    main()
