#!/usr/bin/env python3
"""Write the skeleton of a Rung C report from a counts file, and name what is still missing.

This tool writes structure, not evidence. It reads the two numbers Rung C is built on -- the number
of clusters `k` and the trial count `N` -- and it emits a report that is complete where a fact
decides the field and empty where only the release can decide it.

Four rules, stated here because they are the whole difference between this tool and a form:

  * **Nothing is invented.** A field the tool was not given is empty, never plausible: no hash, no
    date, no signature, no number that did not come from the cells file or from `--evidence`.
  * **Identity is required, not defaulted.** A skeleton that named its own benchmark would be doing
    the thing this repository exists to catch, so the release's name, URL, id, date and commit are
    arguments; without them the tool exits 2 rather than writing a file that looks complete.
  * **Emptiness is printed.** `--check` reads a report and prints the blocking set with the clause,
    the rule and the field, so the distance from "written" to ACCEPTED is a list a reader can work
    through. It also prints any empty field the validator does *not* flag, and the test fails if
    that second list is ever non-empty -- a checklist that silently drops an item is the same defect
    as a check that cannot run.
  * **Only declared keys.** The skeleton is the key set already accepted at Rung C; the tool adds no
    field of its own, because 0.11.0 closed every object a report carries.

Usage:
    python3 tools/init_report.py --cells tests/fixture/cells.csv \
        --name "My benchmark" --url https://example.org/bench \
        --release-id 2026-12-24-mine --release-date 2026-12-24 \
        --commit 0123456789abcdef0123456789abcdef01234567 --out report.json
    python3 tools/init_report.py --cells cells.csv ... --evidence evidence.json   # fill in what is known
    python3 tools/init_report.py --check report.json                             # what is still missing
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VALIDATOR = ROOT / "tools" / "validate.py"
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()

#: Fields that are empty in a fresh skeleton, and what a release has to put there. Keyed by the rule
#: that fires, because a rule ID is permanent and a line number is not.
WHAT_TO_PUT = {
    "R-SCHEMA": "a value of the declared type; the message names the field and the constraint",
    "R-1.1": "triple: trial_unit, cluster_unit, cell, estimand, clock.event, booking.failure, "
             "booking.censoring -- what one trial is, what one cluster is, when the clock starts "
             "and stops, and how a failure and a censoring are booked",
    "R-2.0": "correlation.se_basis: 'cluster' (a parser that averaged trials is not a cluster basis)",
    "R-2.1": "correlation.floor_interval: [k, N] -- k is the floor, not a ceiling",
    "R-3.1": "preregistration: metric, threshold, analysis_plan, exclusions, cohort_rule, as fixed "
             "before the first scored run",
    "R-3.2": "attestations: one ERS-3 attestation with by, role, date, evidence URL and sha256",
    "R-3.4": "attestations: the ERS-3 row's date, evidence and statement",
    "R-5.1": "artifacts.headline_recompute: the commit that was run, the seeds, the scripts with "
             "their sha256, and the absolute tolerance",
    "R-5.3": "attestations: one ERS-5 attestation that the headline was reproduced",
    "R-6.1": "type1: the Type-I table for the claimed significance -- alpha, rate, replications, B, "
             "resolution and split; do not write 0.0",
    "R-6.6": "attestations: one ERS-6 attestation for the Type-I table",
    "R-7.4": "attestations: one ERS-7 attestation for annotation quality (or a declared null result)",
    "R-8.1": "degenerate.rule: the rule by which a constant-outcome cell is declared",
    "R-9.1": "rung.estimator: the name of the estimator the numbers were computed with",
}


def fail(msg: str) -> None:
    print(f"cannot write a report: {msg}", file=sys.stderr)
    raise SystemExit(2)


def read_cells(path: Path) -> tuple[int, int, int]:
    """Return (k, N, declared_cells) from a `cell,k,N` file."""
    if not path.exists():
        fail(f"no cells file at {path}")
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None or not {"k", "N"} <= set(reader.fieldnames):
            fail(f"{path} needs a header with at least `k` and `N`")
        k = n = cells = 0
        seen: set[str] = set()
        for lineno, row in enumerate(reader, start=2):
            try:
                ck, cn = int(row["k"]), int(row["N"])
            except (TypeError, ValueError):
                fail(f"{path}:{lineno}: k and N must be integers")
            if ck < 1 or cn < 1:
                fail(f"{path}:{lineno}: k and N must be at least 1")
            if cn < ck:
                fail(f"{path}:{lineno}: N = {cn} is smaller than k = {ck}; k is a floor, not a ceiling")
            name = (row.get("cell") or "").strip()
            if name:
                if name in seen:
                    fail(f"{path}:{lineno}: cell {name!r} appears twice")
                seen.add(name)
                cells += 1
            k += ck
            n += cn
    if n == 0:
        fail(f"{path}: no cells rows")
    return k, n, max(cells, 1)


def skeleton(k: int, n: int, declared_cells: int, ident: dict[str, str]) -> dict:
    """The accepted Rung C key set, with the facts filled in and the evidence left empty."""
    return {
        "ers_version": VERSION,
        "standard_version_cited": f"EEO-ERS {VERSION}",
        "conformance_target": "benchmark_report",
        "report": {
            "benchmark": ident["name"],
            "url": ident["url"],
            "release": {"id": ident["release_id"], "date": ident["release_date"],
                        "commit": ident["commit"]},
        },
        "triple": {
            "trial_unit": "", "cluster_unit": "", "cell": "",
            "estimand": "", "estimand_form": "", "attribution": "",
            "single_cluster_per_cell": k == 1,
            "clock": {"event": ""},
            "booking": {"failure": "", "censoring": ""},
        },
        "rung": {"claimed": "C", "estimator": ""},
        "units": {"N": n, "k": k, "declared_cells": declared_cells},
        "correlation": {"se_basis": "cluster", "floor_interval": [k, n]},
        "degenerate": {"rule": "constant-outcome cells are declared, not dropped", "excluded": False},
        "artifacts": {
            "version": "ers-artifacts/0.9",
            "headline_recompute": {"commit": "", "seeds": [], "scripts": [], "tolerance_abs": None},
        },
        "preregistration": {"metric": "", "threshold": "", "analysis_plan": "", "exclusions": "",
                            "cohort_rule": ""},
        "type1": [],
        "attestations": [],
    }


def apply_evidence(report: dict, evidence: dict) -> None:
    for path, value in evidence.items():
        parts = path.split(".")
        node = report
        for part in parts[:-1]:
            if not isinstance(node, dict) or part not in node:
                fail(f"evidence names a field the skeleton does not carry: {path}")
            node = node[part]
        if not isinstance(node, dict):
            fail(f"evidence names a field the skeleton does not carry: {path}")
        node[parts[-1]] = value


def vacuous(report: dict) -> list[str]:
    """Clauses this report leaves with nothing to check, and what would bring them in."""
    out = []
    if not report.get("type1"):
        out.append("ERS-6: no significance is claimed (no claims_tests, no type1), so no Type-I "
                   "table is required -- add both if you make one")
    if not report.get("judges"):
        out.append("ERS-11: no judges are declared, so no calibration is owed -- add judges if a "
                   "model, classifier or script produced any reported outcome")
    if not report.get("planner"):
        out.append("ERS-12: no planner is declared, so no search accounting is owed -- add planner "
                   "if the success rate depends on planning with a learned world model")
    if not report.get("stability"):
        out.append("ERS-13: no stability block is declared, so no seed dispersion is claimed -- add "
                   "stability if the headline comes from stochastic training runs")
    if not report.get("annotation"):
        out.append("ERS-7: no annotation quality is reported, so nothing is attested -- add "
                   "annotation, or state the null result explicitly")
    return out


def empties(node, prefix="") -> list[str]:
    """Paths that are present but carry no value."""
    out: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            out += empties(value, f"{prefix}.{key}" if prefix else key)
    elif isinstance(node, list):
        if not node:
            out.append(prefix or "(root)")
        else:
            for i, value in enumerate(node):
                out += empties(value, f"{prefix}[{i}]")
    elif isinstance(node, str) and not node.strip():
        out.append(prefix)
    elif node is None:
        out.append(prefix)
    return out


#: Every field a fresh skeleton leaves empty, and the rule that has to fire for it. This is the
#: checklist `--check` holds the validator to: an obligation with no firing rule is a hole in the
#: check, not a field the release may skip.
OBLIGATIONS: list[tuple[str, str, str]] = [
    ("triple.trial_unit", "R-SCHEMA", ""),
    ("triple.cluster_unit", "R-SCHEMA", ""),
    ("triple.estimand_form", "R-SCHEMA", ""),
    ("triple.attribution", "R-SCHEMA", ""),
    ("triple.clock.tau_s", "R-SCHEMA", ""),
    ("triple.cell", "R-1.1", ""),
    ("triple.estimand", "R-1.1", ""),
    ("triple.clock.event", "R-1.1", ""),
    ("triple.booking.failure", "R-1.1", ""),
    ("triple.booking.censoring", "R-1.1", ""),
    ("rung.estimator", "R-9.1", ""),
    ("preregistration.metric", "R-3.1", ""),
    ("preregistration.threshold", "R-3.1", ""),
    ("preregistration.analysis_plan", "R-3.1", ""),
    ("preregistration.exclusions", "R-3.1", ""),
    ("preregistration.cohort_rule", "R-3.1", ""),
    ("artifacts.headline_recompute.commit", "R-5.1", ""),
    ("artifacts.headline_recompute.seeds", "R-5.1", ""),
    ("artifacts.headline_recompute.scripts", "R-5.1", ""),
    ("artifacts.headline_recompute.tolerance_abs", "R-5.2", ""),
    ("attestations", "R-3.2", ""),
    ("attestations", "R-5.3", ""),
    ("type1", "R-6.1", "conditional: fires once the report claims a significance level"),
    ("attestations", "R-6.6", "conditional: fires once a Type-I table is present"),
    ("attestations", "R-7.4", "conditional: fires once annotation quality is reported"),
]

LINE = re.compile(r"\[\s*(fail|incomplete|missing|attested|passed|warn\w*)\]\s+(ERS-\d+)\s+(R-[\w.]+)\s+(.*)")


def check(path: Path) -> int:
    if not path.exists():
        fail(f"no report at {path}")
    report = json.loads(path.read_text(encoding="utf-8"))
    proc = subprocess.run([sys.executable, str(VALIDATOR), str(path)], capture_output=True, text=True)
    rows: list[tuple[str, str, str, str]] = []
    for line in proc.stdout.splitlines():
        m = LINE.search(line)
        if m and m.group(1) in {"fail", "incomplete", "missing"}:
            rows.append((m.group(3), m.group(2), m.group(4).strip(), m.group(1)))
    seen_rules = {row[0] for row in rows}

    print(f"{path}: " + ("ACCEPTED" if proc.returncode == 0 else "not yet ACCEPTED"))
    if rows:
        print(f"\n{len(rows)} blocking item(s), field by field:\n")
        for rule, clause, message, status in rows:
            field = ""
            m = re.search(r"(?:at |missing: |rule fields missing: )(.*)", message)
            if m:
                field = m.group(1).strip()
            hint = WHAT_TO_PUT.get(rule, "")
            print(f"  {clause:7s} {rule:8s} [{status}] {message}")
            if hint:
                print(f"  {'':7s} {'':8s} put: {hint}")
        print("\n  the validator's own verdict on this file:")
        for line in proc.stdout.splitlines():
            if line.strip().startswith("blocking clauses:"):
                print("   " + line.strip())

    # An empty field the validator never mentions is the failure this tool cannot fix by itself, so
    # it is reported rather than hidden: a checklist with a hole in it looks like a complete one.
    silent = [(f, r, n) for f, r, n in OBLIGATIONS if r not in seen_rules and not n]
    conditional = [(f, r, n) for f, r, n in OBLIGATIONS if r not in seen_rules and n]
    if silent:
        print("\n  empty, and no rule fired for it -- a hole in the check, not in the report:")
        for field, rule, _note in silent:
            print(f"    {field} (expected {rule})")
    for line in vacuous(report):
        print(f"\n  vacuous, and the validator is right to pass it: {line}")
    if conditional:
        print("\n  not yet flaggable, because the release has not declared the thing that makes it")
        print("  mandatory -- fill these when the condition holds:")
        for field, rule, note in conditional:
            print(f"    {field} ({rule}): {note}")
    if proc.returncode == 2:
        print(proc.stderr.strip(), file=sys.stderr)
    return 0 if proc.returncode == 0 and not silent else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Write the skeleton of a Rung C report, or say what is missing.")
    ap.add_argument("--rung", default="C", choices=["C"],
                    help="the rung to write; C is the only one, because A-, A and B need artifacts "
                         "and a tool cannot invent an artifact")
    ap.add_argument("--cells", help="CSV with a header of at least `k,N` and one row per cell")
    ap.add_argument("--name", help="benchmark name, as the release prints it")
    ap.add_argument("--url", help="release page URL")
    ap.add_argument("--release-id", help="release identifier")
    ap.add_argument("--release-date", help="release date, YYYY-MM-DD")
    ap.add_argument("--commit", help="40-hex commit the numbers were produced from")
    ap.add_argument("--evidence", help="JSON of dotted paths to values the release already has")
    ap.add_argument("--out", help="write here instead of stdout")
    ap.add_argument("--check", metavar="REPORT", help="print what this report still needs")
    args = ap.parse_args(argv)

    if args.check:
        return check(Path(args.check))

    missing = [flag for flag, value in
               (("--cells", args.cells), ("--name", args.name), ("--url", args.url),
                ("--release-id", args.release_id), ("--release-date", args.release_date),
                ("--commit", args.commit)) if not value]
    if missing:
        fail("the release's identity is not guessable, so it is required: " + ", ".join(missing))
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.release_date):
        fail("--release-date must be YYYY-MM-DD")
    if not re.fullmatch(r"[0-9a-f]{40}", args.commit):
        fail("--commit must be 40 lowercase hex characters; do not write zeros in place of a commit")

    k, n, cells = read_cells(Path(args.cells))
    report = skeleton(k, n, cells, {
        "name": args.name, "url": args.url, "release_id": args.release_id,
        "release_date": args.release_date, "commit": args.commit,
    })
    if args.evidence:
        apply_evidence(report, json.loads(Path(args.evidence).read_text(encoding="utf-8")))

    text = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"wrote {args.out}: Rung C, k = {k}, N = {n}, {len(empties(report))} field(s) still empty")
        for line in vacuous(report):
            print(f"vacuous until you declare it -- {line}")
        print(f"next: python3 tools/init_report.py --check {args.out}")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
