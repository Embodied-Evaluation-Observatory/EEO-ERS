#!/usr/bin/env python3
"""ERS-13's bounds have to bite from both sides: every rule fails when broken and is silent when kept.

The floor is a level mark, and the level moves with n — 240 cases need 97.5 %, 2 000 need about
96 %. That cannot be shown by a golden fixture alone, because the cells in the accepted fixture
are ordinary: none of them reaches the floor. This probe lifts one cell's rate to 235/240 and
checks that the clause notices the missing mark, then sets the mark and checks that it stops.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = json.loads((ROOT / "tests/golden/accepted_wm/report.json").read_text())


def blocking_with(at_floor: bool | None) -> set[str]:
    doc = json.loads(json.dumps(BASE))
    cell = dict(doc["cells"][0])
    cell["n"], cell["successes"], cell["rate"] = 240, 235, 0.9792
    if at_floor is None:
        cell.pop("at_floor", None)
    else:
        cell["at_floor"] = at_floor
    doc["cells"][0] = cell
    tmp = ROOT / "tests/golden/accepted_wm/_probe.json"
    tmp.write_text(json.dumps(doc, indent=2) + "\n")
    r = subprocess.run([sys.executable, str(ROOT / "tools/validate.py"), str(tmp), "--json"],
                       capture_output=True, text=True)
    tmp.unlink()
    return set(json.loads(r.stdout)["blocking_clauses"])


def clause_fires(doc) -> set[str]:
    """Run check_ers13 alone on a hand-built block, so one rule can be tested without a whole
    report: the schema would otherwise answer for the clause."""
    sys.path.insert(0, str(ROOT / "tools"))
    import validate as V
    rep = V.Report()
    V.check_ers13(doc, rep, "A")
    return {f["rule"] for f in rep.findings if f["status"] in ("fail", "incomplete", "missing")}


def small_arm(n: int, k: int, **cell):
    st = {"seeds": 4, "per_seed": [0.9, 0.91, 0.92, 0.93], "headline": 0.915,
          "aggregation": "mean",
          "training": {"runs_started": 4, "runs_reported": 4, "exclusions": [],
                       "selection_rule": "all"}}
    doc = {"stability": st,
           "cells": [{"cell": f"probe/{n}", "n": n, "successes": k, **cell}]}
    return doc


def main() -> int:
    bad = 0
    # n < 59: the floor is out of reach, and a blank mark must be labelled as such
    for label, cell, want_fire in (
        ("n=40, n of n, no ceiling printed -> R-13.19 fires",
         {"lower95": round(0.05 ** (1 / 40), 4)}, True),
        ("n=40, ceiling printed -> silent",
         {"lower95": round(0.05 ** (1 / 40), 4),
          "attainable_max": round(0.05 ** (1 / 40), 4)}, False),
        ("n=40, floor_unreachable -> silent",
         {"lower95": round(0.05 ** (1 / 40), 4), "floor_unreachable": True}, False),
        ("n=240, 0/240 with a wrong upper bound -> R-13.9 fires",
         None, True),
        ("n=240, 0/240 with the exact bound -> silent",
         {"upper95": round(1 - 0.05 ** (1 / 240), 4)}, False),
        ("best_of_k with no k -> R-13.16 fires", None, True),
    ):
        if "best_of_k" in label:
            doc = small_arm(240, 30)
            doc["stability"]["training"] = {"runs_started": 10, "runs_reported": 4,
                                            "exclusions": [{"count": 6, "reason": "diverged"}],
                                            "selection_rule": "best_of_k"}
            rules = clause_fires(doc)
        elif "0/240" in label:
            dropped = {"cell": "probe/zero", "n": 240, "successes": 0}
            if cell:
                dropped.update(cell)
            doc = small_arm(240, 30)
            doc["cells"] = [dropped]
            rules = clause_fires(doc)
        else:
            rules = clause_fires(small_arm(40, 40, **cell))
        fired = bool(rules)
        cond = fired == want_fire
        print(f"  {'ok  ' if cond else 'FAIL'} {label}")
        bad += 0 if cond else 1
    unmarked = blocking_with(None)
    marked = blocking_with(True)
    below = blocking_with(False)
    for label, cond in (
        ("235/240 unmarked -> ERS-13 fires", "ERS-13" in unmarked),
        ("235/240 marked   -> ERS-13 silent", "ERS-13" not in marked),
        ("235/240 explicitly false -> ERS-13 fires", "ERS-13" in below),
    ):
        print(f"  {'ok  ' if cond else 'FAIL'} {label}")
        bad += 0 if cond else 1
    print("PASS: the bounds reject a broken cell and accept a correct one"
          if not bad else f"FAIL: {bad} of 3 floor behaviours are wrong")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())