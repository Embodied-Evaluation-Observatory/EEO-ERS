#!/usr/bin/env python3
"""Field cross-check: does the clause that rejects each fixture own the field that broke?

Each rejected fixture mutates one field. `schema/clauses.json` lists, for every clause,
the fields that clause is about. This script maps the mutated field to the clause that
lists it, and compares that with the clause whose check actually fired. When the two
disagree, the fixture is teaching the wrong clause — the failure mode that made
`rejected_missing_triple` print ERS-10 while the standard's field table puts the triple
under ERS-1.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLAUSES = json.loads((ROOT / "schema/clauses.json").read_text())

CASES = {
    # fixture: (mutated field, what the mutation does)
    "rejected_missing_triple": ("triple.estimand", "estimand (and estimand_form) deleted"),
    "rejected_unit_confusion": ("correlation.n_eff", "n_eff rewritten as J/deff"),
    "rejected_degenerate_unflagged": ("cells[].flag", "a constant-outcome cell's flag cleared"),
    "rejected_budget_on_floor": ("budget.basis", "a budget declared on the certified floor"),
    "rejected_cell_is_cluster": ("triple.estimand", "one cluster per cell reported as a per-cell rate"),
    "rejected_mixed_singleton_cell": ("triple.estimand", "a mixed suite with three singleton cells reported as per-cell rates"),
    "rejected_rate_tie": ("type1.successes", "17/400 printed as 0.042 where it rounds to 0.043"),
}


def owner(field: str) -> list[str]:
    """Clauses whose field list contains this field (prefix match on the dotted path)."""
    base = field.split("[")[0]
    out = []
    for c in CLAUSES["clauses"]:
        for f in c["fields"]:
            fb = f.split("[")[0]
            if fb == base or fb.startswith(base) or base.startswith(fb):
                out.append(c["id"])
    return sorted(set(out))


def main() -> int:
    bad = 0
    # every rejected fixture in expected.json must appear here, or the cross-check silently
    # covers less than the suite does — the same "green because it asserts too little" failure
    expected = json.loads((ROOT / "tests/golden/expected.json").read_text())
    rejected = [k for k, v in expected.items() if v["verdict"] == "REJECTED"]
    uncovered = [k for k in rejected if k not in CASES]
    if uncovered:
        print(f"  FAIL uncovered rejected fixtures: {', '.join(uncovered)}")
        bad += len(uncovered)
    for case, (field, what) in CASES.items():
        p = ROOT / "tests/golden" / case / "report.json"
        r = subprocess.run([sys.executable, str(ROOT / "tools/validate.py"), str(p), "--json"],
                           capture_output=True, text=True)
        blocking = json.loads(r.stdout)["blocking_clauses"]
        owners = owner(field)
        ok = set(blocking) <= set(owners) and len(blocking) == 1
        print(f"  {'ok  ' if ok else 'FAIL'} {case:<32} mutated {field:<22} "
              f"owned by {'/'.join(owners):<8} fired {','.join(blocking)}")
        if not ok:
            print(f"        mutation: {what}")
            bad += 1
    accepted = [k for k, v in expected.items() if v["verdict"] == "ACCEPTED"]
    print(f"  coverage: {len(CASES)} of {len(rejected)} rejected cases cross-checked; "
          f"{len(accepted)} accepted cases have no blocking clause to check")
    print("PASS: every fixture is rejected by the clause that owns the field it broke"
          if not bad else f"FAIL: {bad} fixture(s) fire a clause that does not own the field")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
