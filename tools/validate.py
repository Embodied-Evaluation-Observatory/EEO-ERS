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

Design note: this validator refuses to do three things. It will not treat a
missing attestation as a pass (attested is not "probably fine"), it will not
treat a declaration as evidence, and it will not report a schema violation
against the clause that happens to be last in the table: a violation is
attributed to the clause that owns the field (schema_root_clause in
schema/clauses.json), because a rejection that names the wrong clause is a
worse failure than no rejection at all.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from decimal import Decimal
import math
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = ROOT / "schema/ers-report.schema.json"
CLAUSES = json.loads((ROOT / "schema/clauses.json").read_text())
ROOT_CLAUSE = CLAUSES.get("schema_root_clause", {})

RHO_TOL = 0.01           # absolute, report vs recomputation
ROUND_TOL = 0.005        # absolute in the last published digit; internal consistency
K_MIN = 2                # below this, rho is undefined rather than small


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

    def warn(self, clause, rule, message):
        self.add(clause, rule, "warning", message)

    @property
    def verdict(self):
        bad = {"fail", "missing", "incomplete"}
        return "REJECTED" if any(f["status"] in bad for f in self.findings) else "ACCEPTED"

    def by_clause(self):
        out = {}
        for f in self.findings:
            out.setdefault(f["clause"], []).append(f)
        return out

    def blocking(self):
        return [f for f in self.findings if f["status"] in ("fail", "missing", "incomplete")]


# ---------------------------------------------------------------- recomputation

def cell_stats(counts):
    """One-way mean squares for a set of (n_i, s_i) pairs (binary outcome)."""
    k = len(counts)
    N = sum(n for n, _ in counts)
    if k < K_MIN or N <= k:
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


def near(a, b, rel=0.0, absolute=0.0):
    if a is None or b is None:
        return False
    if absolute and abs(a - b) <= absolute:
        return True
    if rel and b != 0:
        return abs(a - b) <= rel * abs(b)
    return False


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


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def evidence_immutable(ev: str, entry: dict) -> str:
    """How an attestation's evidence is pinned: 'digest' (MUST), 'form' (SHOULD), or ''.

    The digest carries the weight; the URL form only suggests. A mutable URL whose bytes are
    hashed is stronger than a commit-pinned URL with nothing to compare against, so a report
    that supplies the digest must not be rejected for the shape of its link.
    """
    import re
    if entry.get("evidence_sha256"):
        return "digest"
    if re.search(r"10\.\d{4,9}/\S+", ev):
        return "form"
    if re.search(r"/commit/[0-9a-f]{7,40}", ev) or re.search(r"[?&]ref=[0-9a-f]{7,40}", ev):
        return "form"
    if re.search(r"@[0-9a-f]{7,40}\b", ev):
        return "form"
    return ""


def printed_rate(s: int, R: int, d: int) -> Decimal:
    """s/R rounded half-up to d decimals, in integers.

    Never through float: round(0.0425, 3) is 0.042 because round is half-to-even and 0.0425
    is not binary-representable. The tie is the whole point of this check, so the tie is
    decided by the arithmetic, not by the parity of the last bit.
    """
    return Decimal((2 * s * 10 ** d + R) // (2 * R)).scaleb(-d)


def attainable_max(B: int, alpha: float, rule: str = "<") -> float:
    """Largest grid value p = n/(B+1) that still rejects at alpha."""
    n = B
    while n >= 1:
        p = n / (B + 1)
        if (p < alpha) if rule == "<" else (p <= alpha):
            return round(p, 6)
        n -= 1
    return 0.0


def clause_for_path(path_parts) -> str:
    if not path_parts:
        return "ERS-10"
    root = str(path_parts[0])
    return ROOT_CLAUSE.get(root, "ERS-10")


# -------------------------------------------------------------------- checks

def check_structure(doc, rep):
    """Schema check, attributed to the clause that owns each failing field."""
    if not SCHEMA.exists():
        return
    try:
        import jsonschema
    except ImportError:
        rep.ok("ERS-10", "R-10.0", "schema not enforced: jsonschema not installed")
        return
    schema = json.loads(SCHEMA.read_text())
    validator = jsonschema.Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(doc), key=lambda e: list(e.absolute_path))
    if not errors:
        rep.ok("ERS-1", "R-1.0", "conformance report matches the schema")
        return
    for e in errors[:12]:
        parts = list(e.absolute_path)
        clause = clause_for_path(parts)
        if parts and parts[0] == "attestations" and isinstance(e.instance, dict):
            clause = e.instance.get("clause", "ERS-3")
        where = "/".join(str(x) for x in parts) or "(root)"
        rep.fail(clause, "R-SCHEMA", f"schema violation at {where}: {e.message[:160]}")


def check_ers1(doc, rep, rung):
    t = doc.get("triple") or {}
    need = ["trial_unit", "cluster_unit", "cell", "estimand", "clock", "booking"]
    lacking = [f for f in need if not t.get(f)]
    if not (t.get("clock") or {}).get("event"):
        lacking.append("clock.event")
    for sub in ("failure", "censoring"):
        if not (t.get("booking") or {}).get(sub):
            lacking.append(f"booking.{sub}")
    if lacking:
        rep.incomplete("ERS-1", "R-1.1", f"triple incomplete: {', '.join(lacking)}")
    else:
        rep.ok("ERS-1", "R-1.1", "triple complete")

    # estimand_form is needed when cluster size can be informative, i.e. when the
    # released clusters are of unequal size; fall back to unit mismatch if no table.
    clusters = doc.get("clusters") or []
    sizes = sorted({c["n"] for c in clusters})
    unequal = len(sizes) > 1
    if not t.get("estimand_form"):
        if unequal:
            rep.incomplete("ERS-1", "R-1.2",
                           f"clusters differ in size ({sizes[0]}–{sizes[-1]}), so cluster-average and "
                           "participant-average differ; estimand_form is not declared")
        elif not clusters and t.get("trial_unit") != t.get("cluster_unit"):
            rep.incomplete("ERS-1", "R-1.2",
                           "trial and cluster units differ and no cluster table is released to show "
                           "whether sizes vary; estimand_form is not declared")

    # the mechanical gate, decided structurally: one cluster per cell. String equality
    # of cell and cluster_unit is only an insufficient proxy — a (policy, task) cell whose
    # cluster unit is "task" contains one cluster per cell without the two strings matching.
    per_cell = {}
    for c in clusters:
        per_cell[c.get("cell") or "_"] = per_cell.get(c.get("cell") or "_", 0) + 1
    declared_flag = t.get("single_cluster_per_cell")
    est = (t.get("estimand") or "").lower()
    form = (t.get("estimand_form") or "").lower()
    per_cell_claim = "per-cell" in est or "per-cell" in form
    # which cells, not merely whether all of them: a mixed suite — ten cells with one
    # cluster and forty with a hundred — is not "one cluster per cell", but those ten
    # cells' per-cell rho is just as unidentifiable as if the whole suite had one.
    singleton_cells = sorted(c for c, v in per_cell.items() if v == 1)
    n_cells = len(per_cell)

    if per_cell and per_cell_claim:
        if singleton_cells:
            rep.fail("ERS-1", "R-1.4",
                     f"a per-cell design effect is claimed, but {len(singleton_cells)} of {n_cells} "
                     f"cells hold exactly one cluster ({', '.join(singleton_cells[:4])}"
                     f"{', ...' if len(singleton_cells) > 4 else ''}); a cell with one cluster has no "
                     "identifiable within-cell correlation, so its per-cell rho is the between-cell "
                     "share wearing a per-cell label")
        else:
            rep.ok("ERS-1", "R-1.4",
                   f"every one of the {n_cells} cells holds at least two clusters, so a per-cell "
                   "design effect is identifiable")
    elif not per_cell:
        # no table: the weakest rung. A declaration is then the only evidence, and at Rung C
        # k/m = 1 is a mean, not a per-cell fact — k = 16 over 16 cells can hide one cell with
        # two clusters and one with none. So do not infer it from k and J.
        if per_cell_claim and declared_flag is None:
            rep.incomplete("ERS-1", "R-1.3c",
                           "a per-cell design effect is claimed and no cluster table is released; "
                           "single_cluster_per_cell must be declared rather than inferred from k and J "
                           "(k/m = 1 is a mean, not a per-cell fact)")
        elif declared_flag and per_cell_claim:
            # the declaration itself is allowed only if nothing per-cell is claimed
            rep.fail("ERS-1", "R-1.4",
                     "single_cluster_per_cell is declared together with a per-cell design effect")
        elif declared_flag:
            rep.ok("ERS-1", "R-1.2b", "single cluster per cell declared, no table released to check it")
        else:
            rep.ok("ERS-1", "R-1.3", "no cluster table; nothing per-cell is claimed")
    elif declared_flag and per_cell and not per_cell_claim:
        if all(v == 1 for v in per_cell.values()):
            rep.ok("ERS-1", "R-1.3",
                   f"single cluster per cell declared ({n_cells} cells) with a population-average "
                   "estimand; the between-cell share is heterogeneity, which is what that estimand wants")
        else:
            rep.fail("ERS-1", "R-1.3b",
                     f"single_cluster_per_cell is declared but the cluster table holds up to "
                     f"{max(per_cell.values())} clusters per cell")
    elif declared_flag and per_cell_claim:
        rep.fail("ERS-1", "R-1.4",
                 "a per-cell design effect is claimed for a release that declares one cluster per cell")
    elif per_cell and all(v == 1 for v in per_cell.values()):
        if declared_flag is None:
            rep.fail("ERS-1", "R-1.3",
                     f"every one of the {n_cells} cells holds exactly one cluster, so "
                     "single_cluster_per_cell must be set: the report is describing one cluster per "
                     "cell without saying so")
        else:
            rep.ok("ERS-1", "R-1.3", "single cluster per cell declared and consistent with the table")
    else:
        rep.ok("ERS-1", "R-1.3", "cells hold more than one cluster each")


def check_ers2(doc, rep, rung, base):
    cor = doc.get("correlation") or {}
    units = doc.get("units") or {}
    N, J, k = units.get("N"), units.get("J"), units.get("k")

    if cor.get("se_basis") != "cluster":
        rep.fail("ERS-2", "R-2.0", f"se_basis is {cor.get('se_basis')!r}; must be 'cluster'")

    if rung == "C" or (k is not None and k < K_MIN):
        if rung != "C":
            rep.fail("ERS-2", "R-2.3",
                     f"units.k = {k} < 2: rho, deff and n_eff cannot be estimated from one cluster; "
                     "declare Rung C and print the floor interval")
        fi = cor.get("floor_interval")
        if not fi:
            rep.fail("ERS-2", "R-2.1", "the floor interval [k, N] is not printed")
        elif k and N and not (abs(fi[0] - k) < 1e-9 and abs(fi[1] - N) < 1e-9):
            rep.fail("ERS-2", "R-2.1", f"floor interval {fi} is not [k, N] = [{k}, {N}]")
        else:
            rep.ok("ERS-2", "R-2.1", f"floor interval printed as [k, N] = [{k}, {N}]")
        if cor.get("n_eff") is not None:
            rep.fail("ERS-2", "R-2.2",
                     "a point n_eff is reported; k is a floor and n_eff is unidentified above it")
        if cor.get("rho") is not None or cor.get("deff") is not None:
            rep.fail("ERS-2", "R-2.2b",
                     "rho or deff printed at the floor: a release that can compute them is at Rung A- or above")
        return

    clusters = doc.get("clusters")
    if not clusters or len(clusters) < K_MIN:
        rep.fail("ERS-2", "R-2.3",
                 "no cluster table with at least two clusters: rho cannot be recomputed at this rung")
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

    # (1) does the estimate agree with the recomputation?
    if not near(cor.get("rho"), pooled, absolute=RHO_TOL):
        rep.fail("ERS-2", "R-2.7", f"reported rho {cor.get('rho')} vs recomputed {pooled:.4f} "
                                  f"(tolerance {RHO_TOL} absolute)")
    else:
        rep.ok("ERS-2", "R-2.7", "reported rho within 0.01 of the recomputation")

    # (2) is the report's own arithmetic right? exact on its own rho, same J.
    rho_rep = cor.get("rho")
    if rho_rep is None or J is None:
        rep.fail("ERS-2", "R-2.9", "deff cannot be checked without a reported rho and units.J")
        deff = None
    else:
        deff = 1 + (J - 1) * rho_rep
        if not near(cor.get("deff"), deff, absolute=ROUND_TOL + 0.0005 * abs(deff)):
            rep.fail("ERS-2", "R-2.9",
                     f"deff {cor.get('deff')} != 1+(J-1)rho = {deff:.4f} on the report's own rho "
                     f"(J = {J}); agreement with the recomputation is R-2.7's job, not this rule's")
        else:
            rep.ok("ERS-2", "R-2.9", f"deff consistent with the report's own rho (J = {J})")

    lo, hi = (cor.get("rho_ci95") or [None, None])
    if lo is None or hi is None:
        rep.fail("ERS-2", "R-2.8", "no interval on rho")
    elif lo > hi or lo >= 1 or hi <= -1:
        rep.fail("ERS-2", "R-2.8", f"interval [{lo}, {hi}] is not ordered and inside (-1, 1)")
    elif rho_rep is not None and not (lo - 1e-9 <= rho_rep <= hi + 1e-9):
        rep.fail("ERS-2", "R-2.8", f"interval [{lo}, {hi}] does not contain the reported rho {rho_rep}")
    elif not (lo <= pooled <= hi):
        rep.warn("ERS-2", "R-2.8",
                 f"interval [{lo}, {hi}] does not contain the recomputed rho {pooled:.4f}: "
                 "self-consistent, but the bootstrap did not bracket its own point estimate")
    else:
        rep.ok("ERS-2", "R-2.8", "interval ordered and contains the reported rho")

    if deff and cor.get("n_eff") is not None and N:
        if near(cor.get("n_eff"), J / deff, rel=0.01) and not near(cor["n_eff"], N / deff, rel=0.01):
            rep.fail("ERS-2", "R-2.10",
                     f"n_eff = {cor['n_eff']} equals J/deff, not N/deff: the column is in trial units")
        elif not near(cor.get("n_eff"), N / deff, absolute=ROUND_TOL + 0.0005 * abs(N / deff)):
            rep.fail("ERS-2", "R-2.10", f"n_eff {cor.get('n_eff')} vs N/deff {N/deff:.1f} on the report's own rho")
        else:
            rep.ok("ERS-2", "R-2.10", "n_eff = N/deff on the report's own rho")

    # Annex A.3: J in deff is the J in units.J, and n0 when sizes differ.
    for cell, counts in by_cell.items():
        st = cell_stats(counts)
        if st is None or len({n for n, _ in counts}) <= 1:
            continue
        declared = next((c.get("J") for c in (doc.get("cells") or []) if c.get("cell") == cell), J)
        if declared is not None and abs(declared - st["n0"]) > 0.5:
            rep.fail("ERS-2", "R-2.9b",
                     f"cell {cell}: J = {declared} but the clusters' n0 = {st['n0']:.2f}; deff must use "
                     "the same J the report prints, and n0 when sizes differ")

    for c in doc.get("cells") or []:
        if c.get("rho") is not None and c.get("deff") is not None:
            want = 1 + ((c.get("J") or J) - 1) * c["rho"]
            if not near(c["deff"], want, absolute=ROUND_TOL + 0.0005 * abs(want)):
                rep.fail("ERS-2", "R-2.11", f"cell {c['cell']}: deff inconsistent with its own rho")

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
    kind = evidence_immutable(ev, a)
    if not kind:
        rep.fail("ERS-3", "R-3.5",
                 f"evidence {ev!r} is neither pinned nor hashed: a URL that can be rewritten after "
                 "the fact cannot attest a pre-registration; supply evidence_sha256 (required) or a "
                 "DOI/commit-pinned URL (recommended)")
    elif kind == "form" and not a.get("evidence_sha256"):
        rep.warn("ERS-3", "R-3.5", f"evidence {ev!r} is pinned by URL form only; the digest "
                 "(evidence_sha256) is what makes the bytes checkable, the form is a hint")
    else:
        rep.attested("ERS-3", "R-3.4", f"attested by {a.get('by')} ({a.get('role')}) on {ad}")


def check_ers4(doc, rep, rung, base):
    art = doc.get("artifacts") or {}
    if not art.get("version"):
        rep.incomplete("ERS-4", "R-4.0", "artifact schema version not declared")

    def exists(entry, label, need_digest=True):
        if not entry:
            return None
        p = base / entry.get("path", "")
        if not p.exists():
            rep.fail("ERS-4", f"R-4.{label}", f"declared artifact {entry.get('path')} does not exist")
            return None
        if need_digest:
            digest = entry.get("sha256")
            if not digest:
                rep.fail("ERS-4", f"R-4.{label}d",
                         f"artifact {entry.get('path')} carries no sha256: the claim is not bound to the bytes")
            elif sha256_file(p) != digest:
                rep.fail("ERS-4", f"R-4.{label}d",
                         f"artifact {entry.get('path')} does not match its declared sha256")
        return p

    if rung == "A":
        pt = art.get("per_trial")
        p = exists(pt, "1")
        if p is None:
            rep.missing("ERS-4", "R-4.1", "Rung A requires per-trial rows; none declared")
            return
        fields = set(pt.get("fields") or [])
        need = {"cluster_id", "outcome"}
        if not need <= fields:
            rep.fail("ERS-4", "R-4.2", f"per-trial fields lack {sorted(need - fields)}")
        if not any("t" in f for f in fields):
            rep.fail("ERS-4", "R-4.3", "per-trial fields carry no timestamp: the clock is not checkable")
        rows = load_rows(p)
        if rows is None:
            rep.fail("ERS-4", "R-4.4", "per-trial artifact is not parsable CSV")
            return
        if len(rows) != doc["units"]["N"]:
            rep.fail("ERS-4", "R-4.5", f"per-trial rows {len(rows)} != N {doc['units']['N']}")
        rep.ok("ERS-4", "R-4.5", f"per-trial rows parse and match N ({len(rows)} rows)")
    elif rung == "A-":
        p = exists(art.get("counts"), "6")
        if p is None:
            rep.missing("ERS-4", "R-4.6", "Rung A- requires per-cluster counts")
            return
        rows = load_rows(p)
        if rows is None:
            rep.fail("ERS-4", "R-4.6", "counts artifact is not parsable CSV")
        elif doc["units"].get("k") and len(rows) != doc["units"]["k"]:
            rep.fail("ERS-4", "R-4.6b",
                     f"counts artifact has {len(rows)} rows; at Rung A- it must have one row per "
                     f"cluster, i.e. k = {doc['units']['k']}")
        else:
            rep.ok("ERS-4", "R-4.6", f"per-cluster counts parse, one row per cluster ({len(rows)})")
    elif rung == "B":
        cor = doc.get("correlation") or {}
        if cor.get("se_basis") != "cluster":
            rep.fail("ERS-4", "R-4.7", "Rung B requires a cluster-robust standard error")
        if not doc["units"].get("k"):
            rep.fail("ERS-4", "R-4.7", "Rung B requires the cluster count k")
    else:  # C
        missing = [f for f in ("k", "N") if not doc["units"].get(f)]
        if missing:
            rep.fail("ERS-4", "R-4.8", f"Rung C requires {', '.join(missing)}: the floor interval is [k, N]")
        else:
            rep.ok("ERS-4", "R-4.8", f"Rung C artifact set present (k = {doc['units']['k']}, N = {doc['units']['N']})")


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
        elif abs(res - 1 / (B + 1)) > 1e-9:
            rep.fail("ERS-6", "R-6.4",
                     f"test {t.get('test')!r}: resolution_min {res} != 1/(B+1) = {1/(B+1):.6f}; "
                     "the grid's step is an equality, not a bound")
        am = t.get("attainable_max")
        rule = t.get("attainable_max_comparison") or "<"
        alpha = t.get("alpha")
        if am is None:
            rep.incomplete("ERS-6", "R-6.4b", f"test {t.get('test')!r}: attainable_max not printed")
        elif alpha is None:
            rep.incomplete("ERS-6", "R-6.4b", f"test {t.get('test')!r}: alpha not stated")
        elif abs(am - attainable_max(B, alpha, rule)) > 1e-6:
            rep.fail("ERS-6", "R-6.4b",
                     f"test {t.get('test')!r}: attainable_max {am} != {attainable_max(B, alpha, rule):.3f} "
                     f"for B = {B}, alpha = {alpha}, rule '{rule}'")
        R = t.get("replications")
        basis = t.get("replications_basis")
        d = t.get("rate_rounding_decimals")
        if R is None:
            rep.incomplete("ERS-6", "R-6.4d", f"test {t.get('test')!r}: replications not printed")
        elif basis is None:
            rep.incomplete("ERS-6", "R-6.4e",
                           f"test {t.get('test')!r}: replications_basis not declared; a rate aggregated "
                           "per cell, per policy and over the pool sits on three different grids "
                           "(400, 1600, 3200 for a 400-split 4-object table)")
        elif d is None:
            rep.incomplete("ERS-6", "R-6.4f",
                           f"test {t.get('test')!r}: rate_rounding_decimals not declared")
        elif t.get("rate") is not None:
            # The rate is a count divided by R, printed to d decimals. A correct rounding of
            # 67/1600 is 0.042, and 0.042*1600 = 67.2: integrality is the wrong test.
            half = 0.5 * 10 ** (-d)
            s = t.get("successes")
            if rung in ("A", "A-") and s is None:
                rep.fail("ERS-6", "R-6.4i",
                         f"test {t.get('test')!r}: successes not printed at Rung {rung}; without the "
                         "count the check falls back to the weak form, which at R*10^-d >= 1 accepts "
                         "every printed rate — so the exact comparison is mandatory where it is possible")
            if s is not None:
                # the strong case: the count is printed, so the rate is reconstructible. Rounding
                # is done in integers. s/R is not binary-representable (17/400 = 0.0425), Python's
                # round is half-to-even, and float round(0.0425, 3) gives 0.042 — the wrong verdict
                # at exactly the tie this check exists to adjudicate. The rate is read as a Decimal
                # so its printed digits survive json.load.
                q = printed_rate(s, R, d)
                rate = EXACT_RATES.get(t.get("test"))
                rd = rate if rate is not None else Decimal(str(t["rate"]))
                if s > R or rd != q:
                    rep.fail("ERS-6", "R-6.4h",
                             f"test {t.get('test')!r}: {s}/{R} prints as "
                             f"{q} at {d} decimals, not {t['rate']}; the rate, "
                             "its count and its replication count cannot all be right")
                elif rung in ("A", "A-"):
                    rep.ok("ERS-6", "R-6.4h", f"rate = {s}/{R} to {d} decimals at {basis} level")
            else:
                # both sides in rate units: the count grid's implied rate vs the printed rate
                dev = abs(t["rate"] - round(t["rate"] * R) / R)
                if R * 10 ** (-d) < 1 and dev > half + 1e-9:
                    rep.fail("ERS-6", "R-6.4d",
                             f"test {t.get('test')!r}: rate {t['rate']} needs {t['rate']*R:.2f} counts at "
                             f"R = {R}, but {d} decimals cannot express a rate whose grid is 1/{R}")
                else:
                    rep.ok("ERS-6", "R-6.4d",
                           f"rate expressible at R = {R} ({basis}) to {d} decimals")
            am = t.get("attainable_max")
            if am is not None and t["rate"] > am + 1e-12:
                rep.warn("ERS-6", "R-6.4g",
                         f"test {t.get('test')!r}: observed Type-I rate {t['rate']} exceeds the exact "
                         f"grid ceiling {am}; not a violation — it is a sign that the pooled-resample "
                         "null is not exactly exchangeable")
        am2 = t.get("attainable_max")
        # attainable_max is by construction <= alpha (it is the largest grid point below it),
        # so "am > alpha" can never fire. The empty grid is the real case: with alpha below the
        # finest grid step no p the test can emit is below alpha, and the test cannot reject
        # anything. B >= 999 guarantees a 0.001 step; it guarantees nothing about alpha = 0.001.
        if am2 is not None and am2 == 0:
            rep.fail("ERS-6", "R-6.4c",
                     f"test {t.get('test')!r}: attainable_max = 0 at alpha = {t.get('alpha')}, B = "
                     f"{B}: no point on the 1/(B+1) grid is below alpha, so this test cannot reject "
                     "at its own level on any data")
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
    if not cells:
        if deg.get("excluded") is None:
            rep.incomplete("ERS-8", "R-8.2",
                           "no per-cell table: at this rung the report must at least declare whether any "
                           "cell was excluded under the rule (degenerate.excluded)")
        else:
            rep.ok("ERS-8", "R-8.2", "degenerate rule printed with an exclusion declaration")
        declared = (doc.get("units") or {}).get("declared_cells")
        k = (doc.get("units") or {}).get("k")
        if declared and k and declared > k and deg.get("excluded") is False:
            rep.fail("ERS-8", "R-8.2b",
                     f"{declared} cells declared but only {k} clusters reported, with excluded = false: "
                     "cells went missing without a declaration")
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
    if not budget:
        rep.ok("ERS-9", "R-9.3", "no budget presented")
        return
    basis = budget.get("basis")
    if basis not in ("floor_k", "rho_hi", "borrowed_rho"):
        rep.fail("ERS-9", "R-9.2",
                 f"budget.basis {basis!r} is not an enumerated token (floor_k | rho_hi | borrowed_rho); "
                 "free text cannot be checked and is not accepted")
        return
    if basis == "floor_k":
        rep.fail("ERS-9", "R-9.3",
                 "budget derived from the certified floor: a budget that cannot fail cannot be checked; "
                 "design MUST use an envelope")
        return
    lacking = [f for f in ("rho_hi", "rho_source") if not budget.get(f)]
    if lacking:
        rep.fail("ERS-9", "R-9.3b",
                 f"budget on {basis} requires {', '.join(lacking)}: an envelope without a value and a "
                 "source is a floor with better wording")
        return
    if basis == "borrowed_rho":
        triple = budget.get("rho_source_triple") or {}
        lacking = [f for f in ("trial_unit", "cluster_unit", "estimand") if not triple.get(f)]
        if lacking:
            rep.fail("ERS-9", "R-9.3d",
                     f"borrowed rho is the standard's only legal channel for a number from another "
                     f"benchmark, and the loan must carry its triple; missing {', '.join(lacking)}")
        elif not budget.get("rho_comparability"):
            rep.fail("ERS-9", "R-9.3e",
                     "borrowed rho requires a comparability statement: why this benchmark's nesting, "
                     "clock and estimand make the loan legitimate")
    rho = (doc.get("correlation") or {}).get("rho")
    if rho is not None and budget["rho_hi"] < rho:
        rep.fail("ERS-9", "R-9.3c",
                 f"budget envelope rho_hi = {budget['rho_hi']} is below the reported rho = {rho}: "
                 "an envelope that is not conservative is not an envelope")
    elif rho is not None and budget["rho_hi"] == rho:
        rep.warn("ERS-9", "R-9.3c",
                 f"budget envelope equals the reported rho ({rho}); on a degenerate cell the "
                 "bootstrap upper bound may sit exactly on the point estimate")
    else:
        rep.ok("ERS-9", "R-9.3", f"budget on {basis} with rho_hi = {budget['rho_hi']} and a source")
    rep.ok("ERS-9", "R-9.0", f"rung {rung} declared with estimator {r.get('estimator')!r}")


def check_ers10(doc, rep):
    if not doc.get("ers_version"):
        rep.incomplete("ERS-10", "R-10.1", "ers_version missing")
    cited = doc.get("standard_version_cited") or ""
    if not any(v in cited for v in ("0.9", "1.0")):
        rep.incomplete("ERS-10", "R-10.2", f"standard_version_cited {cited!r} not recognised")
    target = doc.get("conformance_target")
    if target != "benchmark_report":
        rep.fail("ERS-10", "R-10.3",
                 f"conformance_target {target!r} is not a target of this series; 0.9 recognises "
                 "benchmark_report only")


# ---------------------------------------------------------------------- driver

def validate(path: Path):
    rep = Report()
    doc = json.loads(path.read_text())
    # a second parse, only for the digits: 0.042 must compare as 0.042, not as the nearest
    # double, or the count check is decided by binary noise at exactly the tie it adjudicates
    global EXACT_RATES
    EXACT_RATES = {}
    try:
        exact = json.loads(path.read_text(), parse_float=Decimal)
        for row in exact.get("type1") or []:
            EXACT_RATES[row.get("test")] = row.get("rate")
    except Exception:
        pass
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

    by = rep.by_clause()
    return {
        "report": str(path),
        "benchmark": (doc.get("report") or {}).get("benchmark"),
        "rung": rung,
        "conformance_target": doc.get("conformance_target"),
        "verdict": rep.verdict,
        "clause_states": {k: sorted({f["status"] for f in v}) for k, v in by.items()},
        "blocking_clauses": sorted({f["clause"] for f in rep.blocking()}),
        "counts": {
            "pass": sum(1 for f in rep.findings if f["status"] == "pass"),
            "attested": sum(1 for f in rep.findings if f["status"] == "attested"),
            "warning": sum(1 for f in rep.findings if f["status"] == "warning"),
            "blocking": len(rep.blocking()),
        },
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
        c = result["counts"]
        print(f"  {c['pass']} passed, {c['attested']} attested, {c['warning']} warnings, "
              f"{c['blocking']} not satisfied")
        if result["blocking_clauses"]:
            print(f"  blocking clauses: {', '.join(result['blocking_clauses'])}")
    return 0 if result["verdict"] == "ACCEPTED" else 1


if __name__ == "__main__":
    sys.exit(main())
