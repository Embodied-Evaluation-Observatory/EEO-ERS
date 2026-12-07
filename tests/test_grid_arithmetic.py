#!/usr/bin/env python3
"""The rate / replication-count arithmetic, pinned.

Every case here is a way the check has already gone wrong once:

  * 0.042 and 0.043 at R = 400 differ by exactly half a unit of the last place, both from
    a count of 17 over 400. Only integer half-up tells them apart, and only 0.043 is right.
  * 0.042 at R = 1600 is right (67/1600) while 0.042 at R = 400 is wrong: same digits, two
    levels, opposite verdicts. The count is what distinguishes them.
  * at d = 3 and R >= 1000 the printed precision is coarser than the grid, so the
    count-free branch cannot reject anything; it is only informative when R * 10^-d < 1.

Usage: python3 tests/test_grid_arithmetic.py
"""
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools.validate import printed_rate  # noqa: E402

CASES = [
    # s,   R,    d, printed, ok?,   why
    (67, 1600, 3, "0.042", True,  "67/1600 = 0.041875 rounds to 0.042: the paper's own table 7"),
    (93, 1600, 3, "0.058", True,  "93/1600 = 0.058125 rounds to 0.058"),
    (77, 1600, 3, "0.048", True,  "77/1600 = 0.048125 rounds to 0.048"),
    (188, 3200, 3, "0.059", True, "188/3200 = 0.05875 rounds to 0.059 (pooled level)"),
    (17, 400, 3, "0.043", True,  "17/400 = 0.0425: half-up gives 0.043"),
    (17, 400, 3, "0.042", False, "the same count at the same level, printed one step low"),
    (67, 1600, 3, "0.042", True, "the same digits as the failing 400 case, correct at 1600"),
    (188, 3200, 3, "0.058", False, "same digits as the 3200 pass, wrong rounding"),
]

COUNT_FREE = [
    (0.041, 400, 3, False, "needs 16.4 counts: precision finer than the grid"),
    (0.043, 400, 3, True,  "a rounding of 17/400, so the weak form passes it"),
    (0.042, 1600, 3, True, "at R*10^-d = 1.6 the weak form cannot reject anything"),
]


def main() -> int:
    bad = 0
    for s, R, d, printed, want, why in CASES:
        got = printed_rate(s, R, d) == Decimal(printed)
        print(f"  {'ok  ' if got == want else 'FAIL'} {s}/{R} d={d} -> {printed} "
              f"was {got} (expected {want}): {why}")
        bad += got != want
    for rate, R, d, want, why in COUNT_FREE:
        slack = Decimal(1).scaleb(-d) / 2
        got = True if R * 10 ** (-d) >= 1 else abs(Decimal(str(rate)) - Decimal(round(rate * R)) / R) <= slack
        print(f"  {'ok  ' if got == want else 'FAIL'} no count: {rate} at R={R} d={d} "
              f"-> {got} (expected {want}): {why}")
        bad += got != want
    print(f"PASS: {len(CASES) + len(COUNT_FREE)} cases, integer half-up and the weak branch"
          if not bad else f"FAIL: {bad} case(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
