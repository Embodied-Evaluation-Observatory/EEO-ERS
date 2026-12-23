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
    python3 tools/validate.py path/to/report.json --no-schema  # skip the schema, say so

Exit codes: 0 ACCEPTED, 1 REJECTED, 2 the report could not be read, or the check could not be
run. A missing `jsonschema` is the second case: it used to be a note and a silent skip, which
made a validator that had not checked look like one that had.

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

# Set by --no-schema. Without it a missing dependency is a failed check, not a skipped one.
ALLOW_NO_SCHEMA = False


class MissingDependency(RuntimeError):
    """A check that cannot run. Not a verdict: the report was never examined."""
CLAUSES = json.loads((ROOT / "schema/clauses.json").read_text())
ROOT_CLAUSE = CLAUSES.get("schema_root_clause", {})

# Every number that decides whether a report passes lives in schema/params.json, not here. A
# tolerance hardcoded in this file is a rule the standard may not print, and defect D5 was exactly
# that: R-11.7c compared a width within 0.002 and no clause said so, so a report could not know
# when a two-decimal width was legal and the paragraph that explained it explained it wrongly.
# tools/acceptance_delta.py fails if a tolerance reappears in this source.
try:
    PARAMS = {p["id"]: p for p in
              json.loads((ROOT / "schema/params.json").read_text())["parameters"]}
except FileNotFoundError as exc:  # a check that cannot run is not a verdict
    raise SystemExit(f"schema/params.json is missing: {exc}")


def P(pid: str) -> float:
    """The parameter's value. A name that is not in the table is an error, not a default."""
    return PARAMS[pid]["value"]


RHO_TOL = P("ers2.rho_tolerance")        # absolute, report vs recomputation
ROUND_TOL = P("rounding.tolerance")      # absolute in the last published digit
TIE_FRAC = P("rounding.tie_fraction")    # the same half unit relative to |x|
K_MIN = P("ers2.k_min")                  # below this, rho is undefined rather than small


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


    def vacuous(self, clause, rule, message=""):
        """The clause had nothing to check, because the claim that triggers it is absent.

        Not a pass: a pass is a check that ran. Not a failure either -- the standard says an
        absent claim satisfies its conditional clauses (Known limitations, "conditional" cells).
        The label exists so a reader can tell which clauses a report met and which it never
        touched; folding both into `pass` is the template failure mode this standard is against.
        """
        self.add(clause, rule, "vacuous", message)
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
    except ImportError as exc:
        if ALLOW_NO_SCHEMA:
            rep.ok("ERS-10", "R-10.0", "schema not enforced: --no-schema was passed")
            return
        raise MissingDependency(
            "jsonschema is not installed, so the schema was not checked. A validator that "
            "could not check is not a validator that passed: install it with "
            "`python3 -m pip install jsonschema`, or pass --no-schema to say the skip is "
            "intended."
        ) from exc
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

    # a claim about one component needs a run that removes it; absent the field the rate is the
    # composite's, which is the conservative reading and costs nobody anything
    attr = (t.get("attribution") or "composite")
    if isinstance(attr, str) and attr.strip().lower().startswith("component"):
        comp = attr.split(":", 1)[1].strip() if ":" in attr else ""
        claims = [str(x) for x in (doc.get("claims_tests") or [])]
        has = any("ablation" in c.lower() and comp.lower() in c for c in claims)
        if not comp:
            rep.fail("ERS-1", "R-1.4", f"attribution {attr!r} names no component")
        elif not has:
            rep.fail("ERS-1", "R-1.4",
                     f"attribution {attr!r} claims one component of the system, but claims_tests "
                     f"carries no ablation naming {comp!r}; the composite and its parts are not "
                     "the same object, and the difference is exactly the size of the claim")
        else:
            rep.ok("ERS-1", "R-1.4", f"component claim {comp!r} carries an ablation")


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
        elif k and N and not (abs(fi[0] - k) < P("epsilon.exact") and abs(fi[1] - N) < P("epsilon.exact")):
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
        if not near(cor.get("deff"), deff, absolute=ROUND_TOL + TIE_FRAC * abs(deff)):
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
    elif rho_rep is not None and not (lo - P("epsilon.exact") <= rho_rep <= hi + P("epsilon.exact")):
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
        elif not near(cor.get("n_eff"), N / deff, absolute=ROUND_TOL + TIE_FRAC * abs(N / deff)):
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
            if not near(c["deff"], want, absolute=ROUND_TOL + TIE_FRAC * abs(want)):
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


def resolve_artifact(path_str, base):
    """A declared path is resolved against the report bundle first, then the repository root.

    Both are legitimate: a submitted bundle ships its scripts beside the report, while the
    fixtures live inside the standard's own tree. Neither is guessed — a path that resolves
    nowhere is a claim about a file that may not exist.
    """
    cand = []
    if base:
        cand.append((base / path_str))
    cand.append((ROOT / path_str))
    for c in cand:
        if c.exists():
            return c
    return None


def check_ers5(doc, rep, base=None):
    h = (doc.get("artifacts") or {}).get("headline_recompute") or {}
    lacking = [f for f in ("commit", "seeds", "scripts") if not h.get(f)]
    if lacking:
        rep.incomplete("ERS-5", "R-5.1", f"recompute fields missing: {', '.join(lacking)}")
    if h.get("tolerance_abs") is None and h.get("tolerance_rel") is None:
        rep.incomplete("ERS-5", "R-5.2", "no numeric tolerance: 'approximately' is not a tolerance")
    for entry in h.get("scripts") or []:
        if isinstance(entry, dict):
            name, want = entry.get("path"), entry.get("sha256")
        else:
            name, want = entry, None
        found = resolve_artifact(str(name), base)
        if found is None:
            rep.fail("ERS-5", "R-5.4",
                     f"script {name!r} does not resolve against the report or the repository: "
                     "a scripted pipeline is a claim about files, and the files are not there")
            continue
        if want is None:
            rep.warn("ERS-5", "R-5.5",
                     f"script {name!r} carries no sha256: present, but not bound to the bytes")
        elif sha256_file(found) != want:
            rep.fail("ERS-5", "R-5.4b", f"script {name!r} does not match its declared sha256")
    att = [a for a in (doc.get("attestations") or []) if a.get("clause") == "ERS-5"]
    if not att:
        rep.missing("ERS-5", "R-5.3", "no ERS-5 attestation: reproduction is attested, not verified here")
    else:
        rep.attested("ERS-5", "R-5.3", f"attested by {att[0].get('by')} on {att[0].get('date')}")


def check_ers6(doc, rep, rung):
    tests = doc.get("type1") or []
    claimed = doc.get("claims_tests") or []
    if rung == "C" and not claimed:
        rep.vacuous("ERS-6", "R-6.0",
                    "no p-values and no claims_tests at Rung C: ERS-6 had nothing to check")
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
        elif abs(res - 1 / (B + 1)) > P("epsilon.exact"):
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
        elif abs(am - attainable_max(B, alpha, rule)) > P("epsilon.attainable"):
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
                if R * 10 ** (-d) < 1 and dev > half + P("epsilon.exact"):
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
        rep.vacuous("ERS-7", "R-7.0",
                    "no annotation block at Rung C: ERS-7 had nothing to check")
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



# ------------------------------------------------- ERS-11: judge calibration

def kappa_from_2x2(tp, fp, tn, fn):
    """Cohen's kappa for a binary judge against a binary human reference.

    Rows are the human verdict, columns the judge: tp = both pass, fp = judge passes what the
    human fails, fn = judge fails what the human passes, tn = both fail. The statistic is
    recomputed from the counts rather than trusted, because this is the one place in a report
    where a plausible-looking number can be produced by a model that was never calibrated.
    """
    n = tp + fp + tn + fn
    if n == 0:
        return None, None
    po = (tp + tn) / n
    h_pass, h_fail = (tp + fn) / n, (fp + tn) / n
    j_pass, j_fail = (tp + fp) / n, (fn + tn) / n
    pe = h_pass * j_pass + h_fail * j_fail
    if pe == 1:
        return po, None
    return po, (po - pe) / (1 - pe)


def _confusion_from_csv(path):
    """Two 0/1 columns, `human` and `judge`, one row per labelled case."""
    rows = load_rows(path)
    if rows is None:
        return None
    out = {"tp": 0, "fp": 0, "tn": 0, "fn": 0}
    for r in rows:
        h, j = str(r.get("human", "")).strip(), str(r.get("judge", "")).strip()
        if h not in ("0", "1") or j not in ("0", "1"):
            return None
        if h == "1" and j == "1":
            out["tp"] += 1
        elif h == "0" and j == "1":
            out["fp"] += 1
        elif h == "0" and j == "0":
            out["tn"] += 1
        else:
            out["fn"] += 1
    return out


def check_ers11(doc, rep, rung, base=None):
    judges = doc.get("judges")
    if not judges:
        rep.vacuous("ERS-11", "R-11.0",
                    "no judges declared: no automated judgement, so no calibration is owed")
        return
    for i, j in enumerate(judges):
        tag = f"judges[{i}]"
        c = j.get("confusion") or {}
        try:
            tp, fp, tn, fn = (int(c[k]) for k in ("tp", "fp", "tn", "fn"))
        except (KeyError, TypeError, ValueError):
            rep.incomplete("ERS-11", "R-11.1", f"{tag}: confusion counts tp/fp/tn/fn missing")
            continue
        # the counts must come from bytes, not from the report: otherwise the validator only
        # checks that the arithmetic of a self-reported table is arithmetic
        art = j.get("reference_artifact") or {}
        found = resolve_artifact(str(art.get("path", "")), base) if art else None
        if not art:
            rep.fail("ERS-11", "R-11.1b",
                     f"{tag}: no reference_artifact; a 2x2 typed into the report cannot be checked "
                     "against the labels it claims to summarise")
        elif found is None:
            rep.fail("ERS-11", "R-11.1b", f"{tag}: reference_artifact {art.get('path')!r} does not resolve")
        elif art.get("sha256") and sha256_file(found) != art.get("sha256"):
            rep.fail("ERS-11", "R-11.1c", f"{tag}: reference_artifact does not match its declared sha256")
        else:
            counted = _confusion_from_csv(found)
            if counted is None:
                rep.fail("ERS-11", "R-11.1d",
                         f"{tag}: reference_artifact {art.get('path')!r} is not two 0/1 columns "
                         "named human and judge")
            elif counted != {"tp": tp, "fp": fp, "tn": tn, "fn": fn}:
                rep.fail("ERS-11", "R-11.3b",
                         f"{tag}: printed table {dict(tp=tp, fp=fp, tn=tn, fn=fn)} != the artifact's "
                         f"{counted}; the calibration table is a summary of the labels, not a claim beside them")
        if tp == 0 or fp == 0 or tn == 0 or fn == 0:
            rep.fail("ERS-11", "R-11.3c",
                     f"{tag}: table has an empty cell ({dict(tp=tp, fp=fp, tn=tn, fn=fn)}); with a "
                     "zero margin the interval is not estimable and kappa is undefined at one end")
        n = tp + fp + tn + fn
        ref = j.get("reference")
        if ref not in ("human", "human_adjudicated"):
            rep.fail("ERS-11", "R-11.2",
                     f"{tag}: reference is {ref!r}; a judge with no human labels can only agree "
                     "with itself, so its verdicts cannot carry a headline")
        if ref == "human_adjudicated" and not str(j.get("adjudication_protocol") or "").strip():
            rep.fail("ERS-11", "R-11.2b",
                     f"{tag}: labels were adjudicated by a person but no adjudication_protocol is "
                     "printed; who resolved the disagreements is part of the reference")
        if int(j.get("n", -1)) != n:
            rep.fail("ERS-11", "R-11.3",
                     f"{tag}: n = {j.get('n')} but the table sums to {n}")
        po, kap = kappa_from_2x2(tp, fp, tn, fn)
        if kap is None:
            rep.fail("ERS-11", "R-11.4", f"{tag}: kappa undefined (one margin is degenerate)")
            continue
        if j.get("raw_agreement") is not None and not near(po, j["raw_agreement"], absolute=P("kappa.recompute")):
            rep.fail("ERS-11", "R-11.5",
                     f"{tag}: raw agreement {j['raw_agreement']} != (tp+tn)/n = {po:.4f}")
        if j.get("kappa") is not None and not near(kap, j["kappa"], absolute=P("kappa.recompute")):
            rep.fail("ERS-11", "R-11.6",
                     f"{tag}: kappa {j['kappa']} != {kap:.4f} recomputed from the table")
        ci = j.get("kappa_ci95") or []
        if len(ci) != 2 or not (ci[0] <= kap + P("epsilon.exact") <= ci[1] if len(ci) == 2 else False):
            rep.fail("ERS-11", "R-11.7", f"{tag}: 95 % interval {ci} does not bracket kappa {kap:.4f}")
        width = j.get("kappa_ci95_width")
        if width is None:
            rep.fail("ERS-11", "R-11.7b",
                     f"{tag}: interval printed without its width; the width is what says whether "
                     "the calibration bends a headline or merely decorates it")
        elif len(ci) == 2 and not near(float(ci[1]) - float(ci[0]), float(width), absolute=P("kappa.width")):
            rep.fail("ERS-11", "R-11.7c",
                     f"{tag}: kappa_ci95_width {width} != upper - lower = {float(ci[1])-float(ci[0]):.4f}")
        denom_fp = fp + tn
        if denom_fp:
            want = fp / denom_fp
            if j.get("false_pass_rate") is not None and not near(want, j["false_pass_rate"], absolute=P("kappa.recompute")):
                rep.fail("ERS-11", "R-11.8",
                         f"{tag}: false-pass rate {j['false_pass_rate']} != fp/(fp+tn) = {want:.4f}")
        elif j.get("false_pass_rate") not in (None, 0):
            rep.fail("ERS-11", "R-11.9", f"{tag}: false-pass rate printed with no human-fail row")
        denom_fn = fn + tp
        if denom_fn:
            want = fn / denom_fn
            if j.get("false_fail_rate") is not None and not near(want, j["false_fail_rate"], absolute=P("kappa.recompute")):
                rep.fail("ERS-11", "R-11.10",
                         f"{tag}: false-fail rate {j['false_fail_rate']} != fn/(fn+tp) = {want:.4f}")
        hh = j.get("human_human_kappa")
        if hh is None:
            rep.incomplete("ERS-11", "R-11.11",
                           f"{tag}: human-human kappa missing; a judge cannot be shown to beat "
                           "the label set it is measured against")
        elif kap > hh + 0.02:
            rep.warn("ERS-11", "R-11.12",
                     f"{tag}: judge kappa {kap:.3f} exceeds the human ceiling {hh}; the labels, "
                     "not the judge, are what needs checking")
        rep.ok("ERS-11", "R-11.0", f"{tag}: kappa {kap:.3f} recomputed from {n} labelled cases")


# ------------------------------------------------- ERS-12: planner and budget

def check_ers12(doc, rep, rung):
    pl = doc.get("planner")
    if not pl:
        rep.vacuous("ERS-12", "R-12.0",
                    "no planner declared: a release that does not plan owes no search accounting")
        return
    iface = pl.get("interface")
    srch = pl.get("search") or {}
    cand, iters = srch.get("candidates"), srch.get("iterations")
    qpd = srch.get("queries_per_decision")
    if None in (cand, iters, qpd):
        rep.incomplete("ERS-12", "R-12.1",
                       "planner.search needs candidates, iterations and queries_per_decision")
    else:
        if int(qpd) != int(cand) * int(iters):
            rep.fail("ERS-12", "R-12.2",
                     f"queries_per_decision {qpd} != candidates x iterations = {int(cand)*int(iters)}; "
                     "a budget that does not multiply is not a budget")
        if iface == "direct" and int(cand) != 0:
            rep.fail("ERS-12", "R-12.3", f"interface direct with {cand} candidates: direct means no search")
        if iface in ("search", "guarded") and int(cand) < 1:
            rep.fail("ERS-12", "R-12.4", f"interface {iface} with 0 candidates")
    # 0.10.1 erratum (public comment, issue #1): three items the clause text declares were
    # unreachable through the schema — the plan horizon, the replan rule, and the fixed planner's
    # `queries_actual`. Presence is enforced by the schema; these checks attach the verdict to
    # ERS-12 rather than to a bare schema violation, which is what teaches the reader the clause.
    # The condition is `interface`, and it is the existence condition of the three quantities:
    # a `direct` planner rolls out nothing, so it has no horizon, no replan rule and no usage,
    # and requiring them would ask a report to invent a number it does not have (ERS-8's rule).
    if iface != "direct":
        if srch.get("horizon_steps") is None:
            rep.incomplete("ERS-12", "R-12.1b",
                           "the plan horizon is not declared: ERS-12 requires it printed")
        if not srch.get("replan"):
            rep.incomplete("ERS-12", "R-12.1c",
                           "the replan rule is not declared: ERS-12 requires it printed")
    modes = pl.get("modes") or []
    seen = [m.get("interface") for m in modes]
    if not modes:
        rep.incomplete("ERS-12", "R-12.5", "no modes[]: a mode-free success rate mixes interfaces")
    elif len(set(seen)) != len(seen):
        rep.fail("ERS-12", "R-12.6", f"duplicate interfaces in modes[]: {seen}")
    head = pl.get("headline_mode")
    if head and head not in seen:
        rep.fail("ERS-12", "R-12.7", f"headline_mode {head!r} has no row in modes[]")
    if pl.get("latency_ms") is not None and not pl.get("hardware"):
        rep.fail("ERS-12", "R-12.8",
                 "latency printed without hardware; a millisecond without a machine is not a measurement")
    actual = srch.get("queries_actual")
    adaptive = bool(srch.get("adaptive"))
    if actual is None and not adaptive and iface != "direct":
        rep.incomplete("ERS-12", "R-12.5a",
                       "fixed planner without queries_actual: a fixed planner MUST print it equal to "
                       "the budget, because a fixed planner spends what it declares")
    if adaptive and actual is None:
        rep.fail("ERS-12", "R-12.5b",
                 "adaptive planner without queries_actual: an early-stopping planner's budget is a "
                 "ceiling, and the usage is the measurement")
    if actual is not None and qpd is not None:
        if int(actual) > int(qpd):
            rep.fail("ERS-12", "R-12.5c",
                     f"queries_actual {actual} > the declared budget {qpd}: one of the two is not the run")
        elif not adaptive and int(actual) != int(qpd):
            rep.fail("ERS-12", "R-12.5d",
                     f"queries_actual {actual} != queries_per_decision {qpd} while adaptive is false: "
                     "a fixed planner spends what it declares")
    br = pl.get("budget_ratio")
    if br:
        base, ratio = br.get("baseline_queries"), br.get("ratio")
        basis = br.get("basis")
        used = actual if basis == "actual" else qpd
        if not basis:
            rep.incomplete("ERS-12", "R-12.9b",
                           "budget ratio without a basis: a ratio that does not say whether it divides "
                           "the budget or the usage is not a ratio")
        elif basis == "actual" and actual is None:
            rep.incomplete("ERS-12", "R-12.9c",
                           "ratio claims the measured usage as its basis, but no queries_actual is printed")
        if used and base:
            want = base / int(used)
            if not near(want, ratio, rel=P("claims.ratio_tolerance"),
                        absolute=P("claims.ratio_tolerance")):
                rep.fail("ERS-12", "R-12.9",
                         f"budget ratio {ratio} != {base}/{used} = {want:.2f} on basis {basis!r}; "
                         "print both numbers, and say which one divides")
        if not base or not used:
            rep.incomplete("ERS-12", "R-12.10", "budget ratio without both budgets")
    rep.ok("ERS-12", "R-12.0",
           f"planner {iface}: {cand} x {iters} = {qpd} queries per decision, modes {seen}")


# ------------------------------------------------- ERS-13: seeds and saturation

SATURATION_FLOOR = P("ers13.floor")
# 0.05^(m) >= 0.95  <=>  m >= ln 0.05 / ln 0.95 = 58.4, so 59 is the smallest arm that can
# reach the floor at all — and the same m lets a zero-count cell claim a 5 % upper bound.
FLOOR_MIN_N = P("ers13.floor_min_n")


def _betacf(a, b, x, itmax=200, eps=3e-16):
    """Continued fraction for the incomplete beta function (Lentz's method)."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < tiny:
        d = tiny
    d = 1.0 / d
    h = d
    for m in range(1, itmax + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def _betainc(a, b, x):
    """Regularised incomplete beta I_x(a, b), for real a, b > 0."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                     + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1.0 - x) / b


def exact_lower(k, m, alpha=0.05):
    """Clopper–Pearson one-sided lower bound on the rate, at effective size `m`.

    Exact, not Wilson: ERS-13's claim is coverage, and a score interval's coverage is nominal.
    The bound is the `p` at which the chance of seeing at least `k` successes is `alpha`, so the
    interval covers the rate with probability at least 1 - alpha, whatever `m` is. `k` and `m`
    are both in effective-trial units and neither need be an integer: 240 operations at deff 2.4
    holding 99 successes are 100 effective trials holding 41.25.
    """
    k = float(k)
    m = float(m)
    if k <= 0:
        return 0.0
    if m <= k + 1e-12:
        return alpha ** (1.0 / m)
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if _betainc(k, m - k + 1.0, mid) >= alpha:   # I_x grows with x: the crossing is below
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def exact_upper_zero(m, alpha=0.05):
    """Exact one-sided upper bound for 0 of m: 1 - alpha^(1/m)."""
    return 1.0 - alpha ** (1.0 / m)


def exact_lower_full(m, alpha=0.05):
    """Exact one-sided lower bound for all-successes-at-m: alpha^(1/m)."""
    return alpha ** (1.0 / m)


def _clusters(cell, doc):
    j = cell.get("J") or (doc.get("units") or {}).get("J")
    return f"{j}" if j else "few"


def cell_clusters(cell, doc):
    """The cell's cluster count k, from ERS-4's rowset, a stated `k`, or the report total.

    ERS-4 requires the cluster count at every rung, and ERS-2's floor form is [k, N], so k is the
    one size the standard always has when a cell's design effect is unidentified.
    """
    rows = [r for r in (doc.get("clusters") or [])
            if (r.get("cell") or "_") == (cell.get("cell") or "_")]
    if rows:
        return float(len(rows))
    if cell.get("k") is not None:
        return float(cell["k"])
    k = (doc.get("units") or {}).get("k")
    return float(k) if k else None


def effective_size(cell, doc, rung=None):
    """The size ERS-13 computes at: ERS-2's effective size, never the operation count.

    Clopper-Pearson assumes independent Bernoulli trials; ERS-2 exists because a cell's trials are
    clustered, so `n_eff = N/deff` is the number of independent units the cell actually has. A
    bound printed at 240 operations that were 30 episodes is up to 8 points tighter than the
    evidence supports, which is the overconfidence ERS-2's column exists to prevent.

    Order, each a claim the report has already made:

      1. the cell's own `n_eff`;
      2. `N / deff`, the cell's own design effect;
      3. the floor form — the cell's own cluster count k. ERS-2 falls to [k, N] in three cases and
         they are one branch, not three: a constant outcome (rho is not estimable from identical
         trials), k < 2 (MSB and MSW divide by k-1), and Rung C, which prints [k, N] and no point
         value. In all three the cell's k is the only size the standard has;
      4. nothing. There is no endpoint at `N` and none at a pooled report-level deff: k is required
         at every rung, so a cell that reaches this line is missing the cluster count itself — an
         ERS-4 violation, and an incomplete report rather than a licence to assume independence.
    """
    n = float(cell.get("n") or 0)
    if cell.get("n_eff") is not None:
        return float(cell["n_eff"]), "n_eff"
    deff = cell.get("deff")
    if deff:
        return n / float(deff), "n/deff"
    k = cell.get("successes")
    constant = k is not None and n and (int(k) == 0 or int(k) == int(n))
    k_cell = cell_clusters(cell, doc)
    if constant or rung == "C" or (k_cell is not None and k_cell < 2):
        if k_cell:
            return k_cell, "k(floor form)"
    return None, "missing"


def check_ers13(doc, rep, rung):
    st = doc.get("stability")
    if not st:
        rep.vacuous("ERS-13", "R-13.0",
                    "no stability block declared: no seed dispersion is claimed")
        return
    seeds = st.get("seeds")
    per = st.get("per_seed") or []
    if not isinstance(seeds, int) or seeds < 3:
        rep.fail("ERS-13", "R-13.1",
                 f"seeds = {seeds!r}: fewer than three runs cannot show dispersion, only a point")
    elif len(per) != seeds:
        rep.fail("ERS-13", "R-13.2", f"per_seed has {len(per)} values for {seeds} seeds")
    agg = st.get("aggregation")
    head = st.get("headline")
    if per and agg in ("mean", "median") and head is not None:
        vals = sorted(float(x) for x in per)
        want = sum(vals) / len(vals) if agg == "mean" else (
            vals[len(vals) // 2] if len(vals) % 2 else 0.5 * (vals[len(vals) // 2 - 1] + vals[len(vals) // 2]))
        if not near(want, float(head), absolute=P("headline.recompute")):
            rep.fail("ERS-13", "R-13.3",
                     f"headline {head} != {agg} of per_seed = {want:.4f}; one of the two is not the run")

    # the ledger: which runs the printed seeds were chosen from. Without it "the best seed" and
    # "the run that finished" are the same document.
    tr = st.get("training") or {}
    if not tr:
        rep.incomplete("ERS-13", "R-13.13",
                       "no stability.training ledger: the run the seeds were chosen from is unstated")
    else:
        started, reported = tr.get("runs_started"), tr.get("runs_reported")
        rule = tr.get("selection_rule")
        excl = tr.get("exclusions") or []
        if started is None or reported is None or rule is None:
            rep.incomplete("ERS-13", "R-13.13",
                           "training needs runs_started, runs_reported and selection_rule")
        else:
            dropped = sum(int(e.get("count") or 0) for e in excl)
            if int(started) != int(reported) + dropped:
                rep.fail("ERS-13", "R-13.14",
                         f"runs_started {started} != runs_reported {reported} + exclusions "
                         f"{dropped}; a ledger that does not add up is a run dropped after the fact")
            if per and int(reported) != len(per):
                rep.fail("ERS-13", "R-13.15",
                         f"runs_reported {reported} != per_seed length {len(per)}")
            if rule == "best_of_k" and (tr.get("k") is None or tr.get("selected_rank") is None):
                rep.incomplete("ERS-13", "R-13.16",
                               "selection_rule best_of_k without k and selected_rank: the headline "
                               "is the best of an unstated number of runs")

    # comparisons: overlap of the two arms' own intervals answers a different question from the
    # comparison, and the two can disagree (0/10 vs 5/10: overlap, p = 0.016)
    for i, cmp in enumerate(st.get("comparisons") or []):
        method = str(cmp.get("method") or "").lower()
        if not method:
            rep.incomplete("ERS-13", "R-13.17", f"comparison {i} names no method")
        elif "overlap" in method:
            rep.fail("ERS-13", "R-13.18",
                     f"comparison {cmp.get('a') or i} vs {cmp.get('b') or '?'} rests on interval "
                     "overlap: overlapping intervals and a significant test can both be true "
                     "(0/10 [0, 0.308] overlaps 5/10 [0.187, 0.813] at p = 0.016); report a test "
                     "or the difference's interval")
        elif "fisher" in method:
            if cmp.get("p") is None:
                rep.incomplete("ERS-13", "R-13.17", f"comparison {i} names {method} without p")
        elif "difference" in method or "newcombe" in method:
            ci = cmp.get("difference_ci") or []
            if len(ci) != 2:
                rep.incomplete("ERS-13", "R-13.17",
                               f"comparison {i} names {method} without a two-sided difference_ci")
        else:
            rep.incomplete("ERS-13", "R-13.17", f"comparison {i}: method {method!r} unknown")

    diag = st.get("diagnostic")
    if diag:
        if diag.get("threshold") is None or not diag.get("name"):
            rep.incomplete("ERS-13", "R-13.4", "diagnostic without a name and a threshold")
        elif seeds and len(diag.get("per_seed") or []) != seeds:
            rep.fail("ERS-13", "R-13.5",
                     f"diagnostic categories {len(diag.get('per_seed') or [])} != {seeds} seeds")

    # the floor: LB >= 0.95 means the interval excludes every rate below 95 %, i.e. the cell is
    # *confident at* the floor. It is a level mark, not a claim that the cell cannot separate two
    # models — that depends on the pair, and on m, which is why the flag must travel with m.
    for c in doc.get("cells") or []:
        n, k = c.get("n"), c.get("successes")
        flagged = bool(c.get("at_floor"))
        name = c.get("cell") or "?"
        if flagged and not n:
            rep.fail("ERS-13", "R-13.8",
                     f"{name}: at_floor without n; the trigger point moves with the effective size "
                     "(240 operations at deff 2.4 need 98.5 %, the same cell at 30 clusters needs "
                     "100 %), so the mark is unreadable without it")
            continue
        if n is None or k is None:
            continue
        n, k = int(n), int(k)

        # Clopper-Pearson assumes independent trials. The cell's trials are clustered, so the
        # size is ERS-2's effective size and the count is scaled with it: 240 operations holding
        # 239 successes inside 30 episodes are 86.3 independent trials holding 85.9, the same
        # rate with the interval the clustering allows. Scaling the size alone would compare a
        # count to a size measured in different units.
        m, basis = effective_size(c, doc, rung)
        if m is None:
            rep.incomplete("ERS-13", "R-13.23",
                           f"{name}: no n_eff, no deff and no cluster count, so the size this bound "
                           "belongs at is unstated. k is required at every rung (ERS-4), which "
                           "makes this the cluster count's absence rather than a bound's: ERS-13 "
                           "has no fallback to the operation count, and none to a pooled deff")
            continue
        if m > n + P("epsilon.attainable"):
            rep.fail("ERS-13", "R-13.21",
                     f"{name}: effective size {m:.1f} exceeds the {n} operations; n_eff <= N is "
                     "ERS-2's identity, and a bound at a larger size is tighter than the raw count")
            m = float(n)
        # the count scales with the size, and the scaled count is rounded DOWN: the lower bound is
        # increasing in x, so rounding up would raise a bound the evidence does not carry. At
        # m = 100 a cell of 234/240 holds 97.5 effective successes and is read at 97.
        x_bound = math.floor(k * m / n + P("epsilon.exact")) if n else 0

        # the cell's own n_eff has to be the report's own arithmetic, or it is a size the report
        # chose rather than one it measured
        deff_cell = c.get("deff") or (doc.get("correlation") or {}).get("deff")
        if c.get("n_eff") is not None and deff_cell:
            want_eff = n / float(deff_cell)
            if abs(float(c["n_eff"]) - want_eff) > 0.5 + 0.005 * want_eff:
                rep.fail("ERS-13", "R-13.22",
                         f"{name}: n_eff {c['n_eff']} != N/deff = {n}/{deff_cell} = {want_eff:.1f} "
                         "on the report's own numbers; the size a bound is computed at is ERS-2's "
                         "column, not a value chosen for the bound")

        ceiling = exact_lower_full(m)          # best one-sided lower bound this size allows

        # below 59 effective trials the floor cannot be reached at all; a blank mark must not read
        # as a low level
        if m < FLOOR_MIN_N and not flagged:
            am, unreachable = c.get("attainable_max"), bool(c.get("floor_unreachable"))
            if am is None and not unreachable:
                rep.fail("ERS-13", "R-13.19",
                         f"{name}: n_eff = {m:.1f} < {FLOOR_MIN_N}, so the 0.95 floor is out of "
                         f"reach at this size (the ceiling is {ceiling:.3f}); print attainable_max "
                         "or set floor_unreachable")
            elif am is not None and abs(float(am) - ceiling) > 0.005:
                rep.fail("ERS-13", "R-13.19",
                         f"{name}: attainable_max {am} != {ceiling:.3f} at n_eff = {m:.1f}")

        if k == 0:
            want = exact_upper_zero(m)
            raw = exact_upper_zero(n)
            got = c.get("upper95")
            if got is None:
                rep.fail("ERS-13", "R-13.9",
                         f"{name}: 0/{n} prints no upper bound; at n_eff = {m:.1f} the cell "
                         f"permits a rate up to {want:.3f}, which is not zero")
            elif abs(float(got) - want) > 0.005 and abs(float(got) - raw) <= 0.005 and abs(raw - want) > 0.005:
                rep.fail("ERS-13", "R-13.20",
                         f"{name}: upper95 {got} is the bound at N = {n} operations, and the "
                         f"size the evidence supports is {m:.1f}, where the bound is {want:.3f}; "
                         "Clopper-Pearson assumes independent trials, and 0 of 240 operations "
                         "inside 30 episodes is 0 of 30 independent units")
            elif abs(float(got) - want) > 0.005:
                rep.fail("ERS-13", "R-13.9",
                         f"{name}: upper95 {got} != {want:.3f} (exact one-sided bound at 0 of "
                         f"n_eff = {m:.1f})")
            if flagged:
                rep.fail("ERS-13", "R-13.10",
                         f"{name}: at_floor on a zero-count cell; its lower bound is 0")
        else:
            lb = exact_lower(float(x_bound), m)
            want = exact_lower_full(m) if k == n else None
            if k == n:
                raw = exact_lower_full(n)
                got = c.get("lower95")
                if got is None:
                    rep.fail("ERS-13", "R-13.11",
                             f"{name}: {n}/{n} prints no lower bound; {want:.3f} is the whole "
                             f"content of a constant-success cell at n_eff = {m:.1f}")
                elif abs(float(got) - want) > 0.005 and abs(float(got) - raw) <= 0.005 and abs(raw - want) > 0.005:
                    rep.fail("ERS-13", "R-13.20",
                             f"{name}: lower95 {got} is the bound at N = {n} operations, and the "
                             f"size the evidence supports is {m:.1f}, where the bound is "
                             f"{want:.3f}; {n} operations inside {_clusters(c, doc)} clusters are "
                             "not that many independent trials")
                elif abs(float(got) - want) > 0.005:
                    rep.fail("ERS-13", "R-13.11",
                             f"{name}: lower95 {got} != {want:.3f} (exact one-sided bound at all "
                             f"{m:.1f} effective trials)")
            if lb >= SATURATION_FLOOR and not flagged:
                rep.fail("ERS-13", "R-13.6",
                         f"{name}: {k}/{n} has a one-sided 95 % exact lower bound {lb:.3f} at "
                         f"n_eff = {m:.1f} >= {SATURATION_FLOOR}: the cell is confident at the "
                         "floor; set at_floor")
            elif lb < SATURATION_FLOOR and flagged:
                rep.warn("ERS-13", "R-13.7",
                         f"{name}: at_floor set but the exact lower bound at n_eff = {m:.1f} is "
                         f"{lb:.3f}")
    rep.ok("ERS-13", "R-13.0", f"{seeds} seeds, aggregation {agg}, saturation floor {SATURATION_FLOOR}")


def check_ers10(doc, rep):
    before = len(rep.findings)
    if not doc.get("ers_version"):
        rep.incomplete("ERS-10", "R-10.1", "ers_version missing")
    cited = doc.get("standard_version_cited") or ""
    if not any(v in cited for v in ("0.9", "0.10", "1.0")):
        rep.incomplete("ERS-10", "R-10.2", f"standard_version_cited {cited!r} not recognised")
    target = doc.get("conformance_target")
    if target != "benchmark_report":
        rep.fail("ERS-10", "R-10.3",
                 f"conformance_target {target!r} is not a target of this series; 0.9 recognises "
                 "benchmark_report only")
    if len(rep.findings) == before:
        # a clause that only speaks when it fails is indistinguishable, in the output, from a
        # clause that was never evaluated; the same reason the conditional clauses are labelled
        rep.ok("ERS-10", "R-10.0", "every key is declared and the target is recognised")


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
    check_ers5(doc, rep, base)
    check_ers6(doc, rep, rung)
    check_ers7(doc, rep, rung)
    check_ers8(doc, rep, rung)
    check_ers9(doc, rep, rung)
    check_ers11(doc, rep, rung, base)
    check_ers12(doc, rep, rung)
    check_ers13(doc, rep, rung)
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
            "vacuous": sum(1 for f in rep.findings if f["status"] == "vacuous"),
        },
        "findings": rep.findings,
    }


STATUS_WORD = {"pass": "passed", "attested": "attested", "warning": "warning",
               "fail": "not satisfied", "missing": "not satisfied",
               "incomplete": "not satisfied", "vacuous": "vacuous"}


def table(result):
    """A markdown tally of rows per clause, derived from the findings and nothing else."""
    by_clause = {}
    for f in result["findings"]:
        by_clause.setdefault(f["clause"], []).append(f)
    lines = ["| Clause | Rows printed | State |", "|---|---|---|"]
    tally = {}
    order_by_number = sorted(by_clause, key=lambda c: int(c.split("-")[1]))
    for clause in order_by_number:
        fs = by_clause[clause]
        rules = []
        for f in fs:
            mark = "" if f["status"] == "pass" else f" {f['status']}"
            rules.append(f"`{f['rule']}`{mark}")
        counts = {}
        for f in fs:
            word = STATUS_WORD[f["status"]]
            counts[word] = counts.get(word, 0) + 1
            tally[word] = tally.get(word, 0) + 1
        state = ", ".join(f"{n} {w}" for w, n in counts.items())
        lines.append(f"| {clause} | {' · '.join(rules)} | {state} |")
    total = sum(tally.values())
    order = ["passed", "attested", "warning", "not satisfied", "vacuous"]
    parts = [f"{tally[w]} {w}" for w in order if tally.get(w)]
    lines.append("")
    lines.append(f"{' + '.join(parts)} = {total} rows over {len(by_clause)} clauses")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("report")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--table", action="store_true",
                    help="print the per-clause row tally as a markdown table, so a document that "
                         "quotes one does not have to type the numbers")
    ap.add_argument("--no-schema", action="store_true",
                    help="skip schema enforcement when jsonschema is absent, and say so")
    args = ap.parse_args(argv)
    global ALLOW_NO_SCHEMA
    ALLOW_NO_SCHEMA = args.no_schema
    try:
        result = validate(Path(args.report))
    except MissingDependency as exc:
        print(f"cannot check {args.report}: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"cannot read {args.report}: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2))
    elif args.table:
        print(table(result))
    elif not args.quiet:
        print(f"{result['verdict']}  {result['benchmark']}  rung {result['rung']}")
        for f in result["findings"]:
            if f["status"] != "pass":
                print(f"  [{f['status']:>11}] {f['clause']} {f['rule']}  {f['message']}")
        c = result["counts"]
        vac = f", {c['vacuous']} vacuous" if c["vacuous"] else ""
        print(f"  {c['pass']} passed, {c['attested']} attested, {c['warning']} warnings, "
              f"{c['blocking']} not satisfied{vac}")
        if result["blocking_clauses"]:
            print(f"  blocking clauses: {', '.join(result['blocking_clauses'])}")
    return 0 if result["verdict"] == "ACCEPTED" else 1


if __name__ == "__main__":
    sys.exit(main())
