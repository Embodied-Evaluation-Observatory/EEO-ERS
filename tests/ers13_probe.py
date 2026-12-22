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


def blocking_with(at_floor: bool | None, n_eff: float | None = 240.0,
                  successes: int = 235, own_deff: bool = True) -> set[str]:
    """One cell of 240 trials at a chosen effective size, marked, unmarked, or marked false.

    `own_deff=False` leaves the cell without a design effect, so it inherits the report's — which
    is how a report that rewrites one cell's `n_eff` without touching its `deff` looks.
    """
    doc = json.loads(json.dumps(BASE))
    cell = dict(doc["cells"][0])
    for key in ("rho", "J"):
        cell.pop(key, None)
    cell["n"], cell["successes"] = 240, successes
    cell["rate"] = round(successes / 240, 4)
    if n_eff is None:
        cell.pop("n_eff", None)
    else:
        cell["n_eff"] = n_eff
        if own_deff:
            cell["deff"] = round(240.0 / n_eff, 4)
        else:
            cell.pop("deff", None)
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


def clause_fires(doc, rung: str = "A") -> set[str]:
    """Run check_ers13 alone on a hand-built block, so one rule can be tested without a whole
    report: the schema would otherwise answer for the clause."""
    sys.path.insert(0, str(ROOT / "tools"))
    import validate as V
    rep = V.Report()
    V.check_ers13(doc, rep, rung)
    return {f["rule"] for f in rep.findings if f["status"] in ("fail", "incomplete", "missing")}


def small_arm(n: int, k: int, **cell):
    st = {"seeds": 4, "per_seed": [0.9, 0.91, 0.92, 0.93], "headline": 0.915,
          "aggregation": "mean",
          "training": {"runs_started": 4, "runs_reported": 4, "exclusions": [],
                       "selection_rule": "all"}}
    doc = {"stability": st,
           "cells": [{"cell": f"probe/{n}", "n": n, "successes": k,
                      "n_eff": float(n), "deff": 1.0, **cell}]}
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
            dropped = {"cell": "probe/zero", "n": 240, "successes": 0,
                       "n_eff": 240.0, "deff": 1.0}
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
    # one cell of 240 independent trials: the floor still bites at the raw count
    unmarked = blocking_with(None)
    marked = blocking_with(True)
    below = blocking_with(False)
    # the same 240 operations inside 30 episodes: 84.1 independent trials, and the two
    # boundaries move with that size, not with the operation count
    at_eff = blocking_with(None, n_eff=100.0, successes=238)
    no_size = small_arm(240, 235)
    del no_size["cells"][0]["n_eff"], no_size["cells"][0]["deff"]
    no_size_rules = clause_fires(no_size)
    # k is required at every rung, so a cell without n_eff or deff still has a size: the floor form
    with_k = small_arm(240, 235)
    del with_k["cells"][0]["n_eff"], with_k["cells"][0]["deff"]
    with_k["units"] = {"k": 30, "N": 240, "J": 8}
    with_k_rules = clause_fires(with_k)
    # and Rung C prints [k, N] by definition: a non-constant cell there must not read as incomplete
    at_c = small_arm(240, 100)
    del at_c["cells"][0]["n_eff"], at_c["cells"][0]["deff"]
    at_c["units"] = {"k": 30, "N": 240, "J": 8}
    at_c_rules = clause_fires(at_c, rung="C")
    n_eff_rewritten = small_arm(240, 239)
    n_eff_rewritten["cells"][0]["n_eff"] = 200.0
    n_eff_rewritten["correlation"] = {"deff": 2.855}
    rewritten_rules = clause_fires(n_eff_rewritten)
    under_eff = blocking_with(None, n_eff=100.0, successes=234)
    for label, cond in (
        ("235/240 at 240 trials, unmarked -> ERS-13 fires", "ERS-13" in unmarked),
        ("235/240 at 240 trials, marked   -> ERS-13 silent", "ERS-13" not in marked),
        ("235/240 at 240 trials, false    -> ERS-13 fires", "ERS-13" in below),
        ("238/240 at n_eff 100 (99 eff) -> ERS-13 fires", "ERS-13" in at_eff),
        ("234/240 at n_eff 100 (97.5 -> 97) -> ERS-13 silent", "ERS-13" not in under_eff),
        ("no n_eff, no deff, no k -> R-13.23 fires", "R-13.23" in no_size_rules),
        ("no n_eff, no deff, k = 30 -> floor form, silent", "ERS-13" not in with_k_rules),
        ("Rung C, non-constant, no deff -> silent (floor form)", "ERS-13" not in at_c_rules),
        ("n_eff rewritten above N/deff   -> R-13.22 fires", "R-13.22" in rewritten_rules),
    ):
        print(f"  {'ok  ' if cond else 'FAIL'} {label}")
        bad += 0 if cond else 1
    print("PASS: the bounds reject a broken cell and accept a correct one"
          if not bad else f"FAIL: {bad} floor behaviours are wrong")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())