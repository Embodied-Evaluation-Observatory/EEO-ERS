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
    "rejected_judge_no_reference": ("judges[].reference", "a judge with no human reference"),
    "rejected_planner_budget": ("planner.search.queries_per_decision", "300 x 30 candidates printed as 384 queries"),
    "rejected_seed_dispersion": ("stability.per_seed", "a per-seed value changed under a fixed headline"),
    "rejected_judge_empty_cell": ("judges[].confusion.fp", "a zero false-pass margin: kappa undefined at one end"),
    "rejected_judge_artifact_mismatch": ("judges[].reference_artifact", "artifact digest rewritten"),
    "rejected_planner_actual": ("planner.search.queries_actual", "adaptive planner spending 5 000 of a 384 budget"),
    "rejected_script_missing": ("artifacts.headline_recompute.scripts", "a script path that resolves nowhere"),
    "rejected_component_no_ablation": ("triple.attribution", "a component claim with no run that removes it"),
    "rejected_training_ledger": ("stability.training.exclusions", "six runs started, four reported, one exclusion"),
    "rejected_comparison_overlap": ("stability.comparisons", "two arms compared by their own intervals' overlap"),
    "rejected_zero_bound_missing": ("cells[].upper95", "a 0/240 cell printed with no upper bound"),
    # 0.10.2 erratum: the bounds are computed at the effective size, and the mark is exact
    "rejected_floor_unreachable_silent": ("cells[].attainable_max",
                                          "a 240/240 cell inside 30 episodes, ceiling label removed"),
    "rejected_bound_at_operations": ("cells[].upper95",
                                     "a 0/240 cell's bound printed at the operation count"),
    # two clauses read the same column, so this one asserts both: a rewrite of the effective size
    # in the cell and in the report cannot be caught by one clause covering for the other
    "rejected_neff_rewritten": ("cells[].n_eff",
                                "the cell's effective size doubled, and the report's with it",
                                ("ERS-2", "ERS-13")),
    # 0.10.1 erratum (issue #1): the three items ERS-12 declared and nothing enforced
    "rejected_planner_horizon": ("planner.search.horizon_steps", "the plan horizon deleted"),
    "rejected_planner_replan": ("planner.search.replan", "the replan rule deleted"),
    "rejected_planner_fixed_noactual": ("planner.search.queries_actual",
                                        "a fixed planner printing no usage"),
    "rejected_planner_masked": ("planner.search.replan",
                                "replan deleted while the budget also fails to multiply"),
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


def schema_orphans() -> list[str]:
    """Every top-level key of the report schema must belong to some clause.

    Three blocks — judges, planner, stability — sat in the schema from 0.9 with no clause
    owning them: fields nobody verified, in the artefact whose job is to say what gets
    verified. This finds the next one before a reader does.
    """
    schema = json.loads((ROOT / "schema/ers-report.schema.json").read_text())
    out = []
    for key, spec in schema["properties"].items():
        blob = json.dumps(spec)
        if "x-ers-clause: ERS-" in blob:
            continue
        if owner(key):
            continue
        out.append(key)
    return out


def main() -> int:
    bad = 0
    orphans = schema_orphans()
    if orphans:
        print(f"  FAIL top-level keys no clause owns: {', '.join(orphans)}")
        bad += len(orphans)
    else:
        print("  ok   every top-level schema key belongs to a clause")
    # every rejected fixture in expected.json must appear here, or the cross-check silently
    # covers less than the suite does — the same "green because it asserts too little" failure
    expected = json.loads((ROOT / "tests/golden/expected.json").read_text())
    rejected = [k for k, v in expected.items() if v["verdict"] == "REJECTED"]
    uncovered = [k for k in rejected if k not in CASES]
    if uncovered:
        print(f"  FAIL uncovered rejected fixtures: {', '.join(uncovered)}")
        bad += len(uncovered)
    for case, spec in CASES.items():
        field, what = spec[0], spec[1]
        also = tuple(spec[2]) if len(spec) > 2 else ()
        p = ROOT / "tests/golden" / case / "report.json"
        r = subprocess.run([sys.executable, str(ROOT / "tools/validate.py"), str(p), "--json"],
                           capture_output=True, text=True)
        blocking = json.loads(r.stdout)["blocking_clauses"]
        owners = owner(field)
        if also:
            owners = sorted(set(owners) | set(also))
        want = len(also) if also else 1
        ok = set(blocking) <= set(owners) and len(blocking) == want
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
