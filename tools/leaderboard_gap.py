#!/usr/bin/env python3
"""Adjacent-rank gaps, and how many independent observations each one needs.

Reads a published leaderboard (rank, score) and writes back two columns: the gap to the rank above,
and the per-arm number of independent observations at which a difference that size would be
distinguishable from noise.

Convention, stated once because a convention that is not in code drifts by a factor of two:

    n = 2 (z_0.975 + z_0.80)^2 p(1 - p) / delta^2

two arms, a 95 % interval and 80 % power, `delta` the gap in proportion (score/100), and `p` the mean
of the two scores compared. `n` is in independent observations, not trials: a benchmark whose
design effect is 2.8 needs that many trials per arm times 2.8, which is the point of separating the
two. Scores are one-decimal published values; rounding is reported, not corrected.

Usage:
    python3 tools/leaderboard_gap.py examples/leaderboard/fangcheng-2026-12.csv           # print
    python3 tools/leaderboard_gap.py --write examples/leaderboard/fangcheng-2026-12.csv   # fill in
    python3 tools/leaderboard_gap.py --check examples/leaderboard/fangcheng-2026-12.csv   # verify
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path

Z = 1.959963984540054 + 0.8416212335729143


def needed(hi: float, lo: float) -> int:
    gap = (hi - lo) / 100.0
    p = (hi + lo) / 200.0
    return math.ceil(2 * Z * Z * p * (1 - p) / (gap * gap))


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as fh:
        return list(csv.DictReader(fh))


def compute(rs: list[dict[str, str]]) -> list[tuple[str, str, str]]:
    out: list[tuple[str, str, str]] = []
    for i, r in enumerate(rs):
        score = float(r["score"])
        if i == 0:
            out.append((f"{score:.2f}", "", ""))
        else:
            prev = float(rs[i - 1]["score"])
            out.append((f"{score:.2f}", f"{prev - score:.2f}", str(needed(prev, score))))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path", type=Path)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    rs = rows(a.path)
    computed = compute(rs)
    if a.write:
        for r, (score, gap, n) in zip(rs, computed):
            r["score"], r["gap"], r["n_eff_needed"] = score, gap, n
        with a.path.open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["rank", "score", "gap", "n_eff_needed"])
            w.writeheader()
            w.writerows(rs)
        print(f"wrote {a.path}: {len(rs)} rows")
        return 0
    if a.check:
        bad = 0
        for r, (score, gap, n) in zip(rs, computed):
            if r["gap"] != gap or r["n_eff_needed"] != n:
                bad += 1
                print(f"  FAIL rank {r['rank']}: {r['gap']}/{r['n_eff_needed']} "
                      f"!= {gap}/{n}")
        if bad:
            print(f"FAIL: {bad} row(s) disagree with the convention in this file")
            return 1
        print(f"ok   {len(rs)} rows agree with the convention printed in this file")
        return 0
    print(f"{'rank':>5} {'score':>6} {'gap':>6} {'n_eff_needed':>13}")
    for r, (score, gap, n) in zip(rs, computed):
        print(f"{r['rank']:>5} {score:>6} {gap:>6} {n if n else '—':>13}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
