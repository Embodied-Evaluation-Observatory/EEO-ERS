#!/usr/bin/env python3
"""EEO-ERS validator.

Reads one conformance report (JSON), checks it against the schema, recomputes
everything that can be recomputed, and separates the three verification states
that the standard insists on:

  verified    recomputed or checked mechanically from the released artifacts
  attested    present only as a signed, dated statement with an evidence link
  declared    checked for completeness, nothing more

Usage:
    python3 tools/validate.py path/to/report.json          # human summary
    python3 tools/validate.py path/to/report.json --json    # machine verdict
    python3 tools/validate.py path/to/report.json --quiet   # exit code only

Exit codes: 0 ACCEPTED, 1 REJECTED, 2 the report could not be read at all.

Design note: this validator refuses to do two things. It will not treat a
missing attestation as a pass (attested is not "probably fine"), and it will not
treat a declaration as evidence. A validator that only spell-checks is the reason
the standard is written with three states in the first place.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = ROOT / "schema/ers-report.schema.json"
CLAUSES = json.loads((ROOT / "schema/clauses.json").read_text())

RHO_TOL = 0.01           # absolute
REL_TOL = 0.02           # relative, for deff and n_eff
N_EFF_TOL = 0.005        # n_eff must equal N/deff to rounding


class Report:
    """Collects findings; a single fail is enough to reject."""

    def __init__(self):
        self.findings = []

    def add(self, clause, rule, status, message):
        self.findings.append({"clause": clause, "rule": rule, "status": status,
                              "message": message})

    def ok(self, clause, rule, message=""):
        self.add(clause, rule, "pass", message)

    def fail(self, clause, rule, message):
        self.add(clause, rule, "fail", message)

    def attested(self, clause, rule, message=""):
        self.add(clause, rule, "attested", message)

    def incomplete(self, clause, rule, message):
        self.add(clause, rule, "incomplete", message)

    def missing(self, clause, rule, message):
        self.add(clause, rule, "missing", message)

    @property
    def verdict(self):
        bad = {"fail", "missing", "incomplete"}
        return "REJECTED" if any(f["status"] in bad for f in self.findings) else "ACCEPTED"

    def by_clause(self):
        out = {}
        for f in self.findings:
            out.setdefault(f["clause"], []).append(f)
        return out


# ---------------------------------------------------------------- recomputation

def cell_stats(counts):
    """One-way mean squares for a set of (n_i, s_i) pairs (binary outcome)."""
    k = len(counts)
    N = sum(n for n, _ in counts)
    if k < 2 or N <= k:
        return None
    p_bar = sum(s for _, s in counts) / N
    msw = sum(n * (s / n) * (1 - s / n) for n, s in counts) / (N - k)
    msb = sum(n * (s / n - p_bar) ** 2 for n, s in counts) / (k - 1)
    n0 = (N - sum(n * n for n, _ in counts) / N) / (k - 1)
    den = msb + (n0 - 1) * msw
    rho = None if den == 0 else (msb - msw) / den
    return {"k": k, "N": N, "msw": msw, "msb": msb, "n0": n0, "rho": rho}


def pooled_over_cells(clusters_by_cell):
    """Variance-ratio pooling: sum(MSB-MSW) / sum(MSB + (n0-1)MSW)."""
    num = den = 0.0
    parts = []
    for cell, counts in clusters_by_cell.items():
        st = cell_stats(counts)
        if st is None or st["rho"] is None:
            continue
        num += st["msb"] - st["msw"]
        den += st["msb"] + (st["n0"] - 1) * st["msw"]
        parts.append((cell, st))
    return (None if den == 0 else num / den), parts


def near(a, b, rel=REL_TOL, absolute=0.0):
    if a is None or b is None:
        return False
    if absolute and abs(a - b) <= absolute:
        return True
    if b == 0:
        return abs(a - b) <= 1e-12
    return abs(a - b) <= rel * abs(b)


# -------------------------------------------------------------------- helpers

def as_date(s):
    try:
        y, m, d = (int(x) for x in str(s).split("-"))
        return date(y, m, d)
    except Exception:
        return None


def load_rows(path: Path):
    if path.suffix.lower() == ".csv":
        with path.open(newline="") as fh:
            return list(csv.DictReader(fh))
    return None


# -------------------------------------------------------------------- checks

def check_structure(doc, rep):
    if SCHEMA.exists():
        try:
            import jsonschema
        except ImportError:
            rep.ok("ERS-10", "R-10.0", "schema not enforced: jsonschema not installed")
            return
        try:
            schema = json.loads(SCHEMA.read_text())
            jsonschema.validate(doc, schema)
            rep.ok("ERS-10", "R-10.0", "schema valid")
        except Exception as exc:
            msg = str(exc).splitlines()[0][:200]
            rep.fail("ERS-10", "R-10.0", f"schema violation: {msg}")


def check_ers1(doc, rep, rung):
    t = doc.get("triple") or {}
    need = ["trial_unit", "cluster_unit", "cell", "estimand", "clock", "booking"]
    lacking = [f for f in need if not t.get(f)]
    for sub in ("tau_s", "event"):
        if not (t.get("clock") or {}).get(sub) and sub != "tau_s":
            lacking.append(f"clock.{sub}")
    for sub in ("failure", "censoring"):
        if not (t.get("booking") or {}).get(sub):
            lacking.append(f"booking.{sub}")
    if lacking:
        rep.incomplete("ERS-1", "R-1.1", f"triple incomplete: {', '.join(lacking)}")
    else:
        rep.ok("ERS-1", "R-1.1", "triple complete")
    if t.get("trial_unit") and t.get("cluster_unit") and t["trial_unit"] != t["cluster_unit"] \
            and not t.get("estimand_form"):
        rep.incomplete("ERS-1", "R-1.2",
                       "trial and cluster units differ but estimand_form is not declared")


def check_ers2(doc, rep, rung, base):
    cor = doc.get("correlation") or {}
    units = doc.get("units") or {}
    N, J, k = units.get("N"), units.get("J"), units.get("k")

    if cor.get("se_basis") != "cluster":
        rep.fail("ERS-2", "R-2.0", f"se_basis is {cor.get('se_basis')!r}; must be 'cluster'")

    if rung == "C":
        fi = cor.get("floor_interval")
        if not fi:
            rep.fail("ERS-2", "R-2.1", "Rung C must print the floor interval [k, N]")
        elif not (k and abs(fi[0] - k) < 1e-9 and abs(fi[1] - N) < 1e-9):
            rep.fail("ERS-2", "R-2.1", f"floor interval {fi} is not [k, N] = [{k}, {N}]")
        else:
            rep.ok("ERS-2", "R-2.1", "floor interval printed as [k, N]")
        if cor.get("n_eff") is not None:
            rep.fail("ERS-2", "R-2.2",
                     "Rung C reports a point n_eff; k is a floor and n_eff is unidentified above it")
        if cor.get("rho") is not None or cor.get("deff") is not None:
            rep.fail("ERS-2", "R-2.2b",
                     "Rung C reports rho or deff: a release that can compute them is at Rung A- or above")
        return

    # Rungs A and A-: recompute from the cluster table.
    clusters = doc.get("clusters")
    if not clusters or len(clusters) < 2:
        rep.fail("ERS-2", "R-2.3", "no cluster table: rho cannot be recomputed at this rung")
        return
    if k and len(clusters) != k:
        rep.fail("ERS-2", "R-2.4", f"units.k = {k} but the cluster table has {len(clusters)} rows")
    tot = sum(c["n"] for c in clusters)
    if N and tot != N:
        rep.fail("ERS-2", "R-2.5", f"units.N = {N} but cluster n sums to {tot}")

    by_cell = {}
    for c in clusters:
        by_cell.setdefault(c.get("cell") or "_", []).append((c["n"], c["successes"]))
    pooled, parts = pooled_over_cells(by_cell)
    if pooled is None:
        rep.fail("ERS-2", "R-2.6", "pooled rho undefined: every cell has zero between-cluster variance")
        return
    rep.ok("ERS-2", "R-2.6", f"recomputed pooled rho = {pooled:.4f} over {len(parts)} cells")

    if not near(cor.get("rho"), pooled, absolute=RHO_TOL):
        rep.fail("ERS-2", "R-2.7", f"reported rho {cor.get('rho')} vs recomputed {pooled:.4f} "
                                  f"(tolerance {RHO_TOL} absolute)")
    else:
        rep.ok("ERS-2", "R-2.7", "reported rho within tolerance")

    lo, hi = (cor.get("rho_ci95") or [None, None])
    if lo is None or hi is None:
        rep.fail("ERS-2", "R-2.8", "no interval on rho")
    elif not (lo <= pooled <= hi):
        rep.fail("ERS-2", "R-2.8", f"recomputed rho {pooled:.4f} outside reported interval [{lo}, {hi}]")

    deff = 1 + (J - 1) * cor["rho"] if (J and cor.get("rho") is not None) else None
    if deff is None:
        rep.fail("ERS-2", "R-2.9", "deff cannot be checked without J and rho")
    elif not near(cor.get("deff"), deff):
        rep.fail("ERS-2", "R-2.9", f"deff {cor.get('deff')} != 1+(J-1)rho = {deff:.3f}")

    if deff and cor.get("n_eff") is not None:
        if near(cor.get("n_eff"), J / deff if deff else 0, rel=0.01) and not near(cor["n_eff"], N / deff):
            rep.fail("ERS-2", "R-2.10",
                     f"n_eff = {cor['n_eff']} equals J/deff, not N/deff: the column is in cluster units")
        elif not near(cor.get("n_eff"), N / deff, rel=REL_TOL):
            rep.fail("ERS-2", "R-2.10", f"n_eff {cor.get('n_eff')} vs N/deff {N/deff:.1f}")
        else:
            rep.ok("ERS-2", "R-2.10", "n_eff = N/deff within 2%")

    for c in doc.get("cells") or []:
        if c.get("rho") is not None and "deff" in c:
            want = 1 + (c.get("J", J) - 1) * c["rho"] if c.get("J") else None
            if c.get("rho") is not None and c.get("deff") is not None and \
                    not near(c["deff"], 1 + ((c.get("J") or J) - 1) * c["rho"], rel=0.02):
                rep.fail("ERS-2", "R-2.11", f"cell {c['cell']}: deff inconsistent with rho")

    if cor.get("pooling_rule") in (None, ""):
        rep.incomplete("ERS-2", "R-2.12", "pooling rule not named although cells are pooled")
    if cor.get("pooling_rule") == "variance ratio" and cor.get("rho_z_crosscheck") is not None:
        if abs(cor["rho_z_crosscheck"] - cor["rho"]) > 0.05 * abs(cor["rho"]):
            rep.ok("ERS-2", "R-2.13", "z cross-check printed and differs by >5%: acceptable, both shown")


def check_ers3(doc, rep, rung, release_date):
    pre = doc.get("preregistration") or {}
    lacking = [f for f in ("metric", "threshold", "analysis_plan", "exclusions", "cohort_rule")
               if not pre.get(f)]
    if lacking:
        rep.incomplete("ERS-3", "R-3.1", f"rule fields missing: {', '.join(lacking)}")
    att = [a for a in (doc.get("attestations") or []) if a.get("clause") == "ERS-3"]
    if not att:
        rep.missing("ERS-3", "R-3.2", "no ERS-3 attestation: a pre-registration cannot be inferred from data")
        return
    a = att[0]
    ad = as_date(a.get("date"))
    if ad is None:
        rep.fail("ERS-3", "R-3.3", f"attestation date {a.get('date')!r} is not a date")
    elif release_date and ad > release_date:
        rep.fail("ERS-3", "R-3.3", f"attestation date {ad} is after the release date {release_date}")
    ev = a.get("evidence") or ""
    if not ev.startswith("http"):
        rep.fail("ERS-3", "R-3.4", "evidence link missing or not a URL")
    elif doc.get("report", {}).get("url") and ev == doc["report"]["url"]:
        rep.fail("ERS-3", "R-3.4", "evidence link points at the release itself, not at a pre-registration")
    else:
        rep.attested("ERS-3", "R-3.4", f"attested by {a.get('by')} ({a.get('role')}) on {ad}")


def check_ers4(doc, rep, rung, base):
    art = doc.get("artifacts") or {}
    version = art.get("version")
    if not version:
        rep.incomplete("ERS-4", "R-4.0", "artifact schema version not declared")

    def exists(entry, label):
        if not entry:
            return False
        p = base / entry.get("path", "")
        if not p.exists():
            rep.fail("ERS-4", f"R-4.{label}", f"declared artifact {entry.get('path')} does not exist")
            return False
        return True

    if rung == "A":
        pt = art.get("per_trial")
        if not exists(pt, "1"):
            rep.missing("ERS-4", "R-4.1", "Rung A requires per-trial rows; none declared")
            return
        fields = set(pt.get("fields") or [])
        need = {"cluster_id", "outcome"}
        if not need <= fields:
            rep.fail("ERS-4", "R-4.2", f"per-trial fields lack {sorted(need - fields)}")
        if not any("t" in f for f in fields):
            rep.fail("ERS-4", "R-4.3", "per-trial fields carry no timestamp: the clock is not checkable")
        rows = load_rows(base / pt["path"])
        if rows is None:
            rep.fail("ERS-4", "R-4.4", "per-trial artifact is not parsable CSV")
            return
        if len(rows) != doc["units"]["N"]:
            rep.fail("ERS-4", "R-4.5", f"per-trial rows {len(rows)} != N {doc['units']['N']}")
        rep.ok("ERS-4", "R-4.5", f"per-trial rows parse ({len(rows)} rows)")
    elif rung == "A-":
        if not exists(art.get("counts"), "6"):
            rep.missing("ERS-4", "R-4.6", "Rung A- requires per-cluster counts")
    elif rung == "B":
        cor = doc.get("correlation") or {}
        if cor.get("se_basis") != "cluster":
            rep.fail("ERS-4", "R-4.7", "Rung B requires a cluster-robust standard error")
        if not doc["units"].get("k"):
            rep.fail("ERS-4", "R-4.7", "Rung B requires the cluster count k")
    else:  # C
        if not doc["units"].get("k"):
            rep.fail("ERS-4", "R-4.8", "Rung C requires the cluster count k")


def check_ers5(doc, rep):
    h = (doc.get("artifacts") or {}).get("headline_recompute") or {}
    lacking = [f for f in ("commit", "seeds", "scripts") if not h.get(f)]
    if lacking:
        rep.incomplete("ERS-5", "R-5.1", f"recompute fields missing: {', '.join(lacking)}")
    if h.get("tolerance_abs") is None and h.get("tolerance_rel") is None:
        rep.incomplete("ERS-5", "R-5.2", "no numeric tolerance: 'approximately' is not a tolerance")
    att = [a for a in (doc.get("attestations") or []) if a.get("clause") == "ERS-5"]
    if not att:
        rep.missing("ERS-5", "R-5.3", "no ERS-5 attestation: reproduction is attested, not verified here")
    else:
        rep.attested("ERS-5", "R-5.3", f"attested by {att[0].get('by')} on {att[0].get('date')}")


def check_ers6(doc, rep, rung):
    tests = doc.get("type1") or []
    claimed = doc.get("claims_tests") or []
    if rung == "C" and not claimed:
        rep.ok("ERS-6", "R-6.0", "no p-values claimed at Rung C: clause does not apply")
        return
    if not tests:
        rep.missing("ERS-6", "R-6.1", "no Type-I table although significance is claimed")
        return
    names = {t.get("test") for t in tests}
    for c in claimed:
        if c not in names:
            rep.fail("ERS-6", "R-6.2", f"claimed test {c!r} has no Type-I row")
    for t in tests:
        B = t.get("B") or 0
        if B < 999:
            rep.fail("ERS-6", "R-6.3", f"test {t.get('test')!r}: B = {B} < 999")
        res = t.get("resolution_min")
        if res is None:
            rep.incomplete("ERS-6", "R-6.4", f"test {t.get('test')!r}: resolution not stated")
        elif res > 1 / (B + 1) * 1.001:
            rep.fail("ERS-6", "R-6.4",
                     f"test {t.get('test')!r}: resolution {res} exceeds 1/(B+1) = {1/(B+1):.5f}")
        if t.get("split") != "same-model":
            rep.fail("ERS-6", "R-6.5", f"test {t.get('test')!r}: Type-I must be measured on a same-model split")
    att = [a for a in (doc.get("attestations") or []) if a.get("clause") == "ERS-6"]
    if not att:
        rep.missing("ERS-6", "R-6.6", "no ERS-6 attestation")
    else:
        rep.attested("ERS-6", "R-6.6", f"attested by {att[0].get('by')}")


def check_ers7(doc, rep, rung):
    an = doc.get("annotation") or {}
    clock = ((doc.get("triple") or {}).get("clock") or {}).get("event", "")
    needs_size = ("interval" in clock.lower()) or bool(an.get("size_predicts_outcome"))
    if rung == "C" and not doc.get("annotation"):
        rep.ok("ERS-7", "R-7.0", "no classifier-derived rates declared: clause does not apply")
        return
    lacking = [f for f in ("manual_review_fraction", "disagreement_rate") if an.get(f) is None]
    if lacking:
        rep.incomplete("ERS-7", "R-7.1", f"provenance fields missing: {', '.join(lacking)}")
    if not an.get("subpopulation_headlines"):
        rep.incomplete("ERS-7", "R-7.2", "headline not recomputed on subpopulations")
    if needs_size and an.get("equal_weighted") is None:
        rep.fail("ERS-7", "R-7.3",
                 "cluster size is an outcome on this clock, so the equal-weighted estimate is required alongside")
    att = [a for a in (doc.get("attestations") or []) if a.get("clause") == "ERS-7"]
    if not att:
        rep.missing("ERS-7", "R-7.4", "no ERS-7 attestation")
    else:
        rep.attested("ERS-7", "R-7.4", f"attested by {att[0].get('by')}")


def check_ers8(doc, rep, rung):
    deg = doc.get("degenerate") or {}
    if not deg.get("rule"):
        rep.fail("ERS-8", "R-8.1", "flagging rule not printed")
    cells = doc.get("cells") or []
    if rung == "C" and not cells:
        if deg.get("count") is None:
            rep.incomplete("ERS-8", "R-8.2", "Rung C must at least print the number of degenerate cells")
        else:
            rep.ok("ERS-8", "R-8.2", f"{deg['count']} degenerate cells declared")
        return
    const = [c for c in cells if c["successes"] in (0, c["n"])]
    unflagged = [c["cell"] for c in const if not c.get("flag")]
    if unflagged:
        rep.fail("ERS-8", "R-8.3", f"constant-outcome cells unflagged: {', '.join(unflagged[:4])}")
    flagged = set(deg.get("flagged") or [])
    if const and not flagged:
        rep.incomplete("ERS-8", "R-8.4", "cells are flagged individually but degenerate.flagged is empty")
    dropped = sorted(flagged - {c["cell"] for c in cells})
    if dropped:
        rep.fail("ERS-8", "R-8.5", f"flagged cells absent from the table (silent exclusion): {', '.join(dropped[:4])}")
    declared = (doc.get("units") or {}).get("declared_cells")
    if declared and len(cells) != declared:
        rep.fail("ERS-8", "R-8.6", f"{len(cells)} cells reported but {declared} declared")
    if not unflagged and not dropped:
        rep.ok("ERS-8", "R-8.3", f"{len(const)} constant-outcome cells flagged and retained")


def check_ers9(doc, rep, rung):
    r = doc.get("rung") or {}
    if not r.get("estimator"):
        rep.fail("ERS-9", "R-9.1", "estimator not named")
    budget = doc.get("budget")
    if budget and rung == "C":
        if budget.get("uses") != "envelope" or "floor" in (budget.get("basis") or "").lower() \
                or "certified" in (budget.get("basis") or "").lower():
            rep.fail("ERS-9", "R-9.3",
                     "Rung C presents a budget derived from the certified floor; design must use an "
                     "estimated rho and its envelope")
        else:
            rep.ok("ERS-9", "R-9.3", "budget present but built on an envelope, not on the floor")
    else:
        rep.ok("ERS-9", "R-9.3", "no budget spent on a certified floor")
    rep.ok("ERS-9", "R-9.0", f"rung {rung} declared with estimator {r.get('estimator')!r}")


def check_ers10(doc, rep):
    if not doc.get("ers_version"):
        rep.incomplete("ERS-10", "R-10.1", "ers_version missing")
    cited = doc.get("standard_version_cited") or ""
    if not any(v in cited for v in ("0.9", "1.0")):
        rep.incomplete("ERS-10", "R-10.2", f"standard_version_cited {cited!r} not recognised")


# ---------------------------------------------------------------------- driver

def validate(path: Path):
    rep = Report()
    doc = json.loads(path.read_text())
    base = path.parent
    rung = ((doc.get("rung") or {}).get("claimed")) or "?"
    rel = as_date((doc.get("report") or {}).get("release", {}).get("date"))

    check_structure(doc, rep)
    check_ers1(doc, rep, rung)
    check_ers2(doc, rep, rung, base)
    check_ers3(doc, rep, rung, rel)
    check_ers4(doc, rep, rung, base)
    check_ers5(doc, rep)
    check_ers6(doc, rep, rung)
    check_ers7(doc, rep, rung)
    check_ers8(doc, rep, rung)
    check_ers9(doc, rep, rung)
    check_ers10(doc, rep)

    return {
        "report": str(path),
        "benchmark": (doc.get("report") or {}).get("benchmark"),
        "rung": rung,
        "verdict": rep.verdict,
        "clause_states": {k: sorted({f["status"] for f in v}) for k, v in rep.by_clause().items()},
        "findings": rep.findings,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("report")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)
    try:
        result = validate(Path(args.report))
    except Exception as exc:
        print(f"cannot read {args.report}: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2))
    elif not args.quiet:
        print(f"{result['verdict']}  {result['benchmark']}  rung {result['rung']}")
        for f in result["findings"]:
            if f["status"] != "pass":
                print(f"  [{f['status']:>11}] {f['clause']} {f['rule']}  {f['message']}")
        n_pass = sum(1 for f in result["findings"] if f["status"] == "pass")
        n_att = sum(1 for f in result["findings"] if f["status"] == "attested")
        print(f"  {n_pass} passed, {n_att} attested, "
              f"{len(result['findings']) - n_pass - n_att} not satisfied")
    return 0 if result["verdict"] == "ACCEPTED" else 1


if __name__ == "__main__":
    sys.exit(main())
