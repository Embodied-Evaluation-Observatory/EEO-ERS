#!/usr/bin/env python3
"""Reproduce the rung-B probe: is the level reachable, and is its number ever computed?

    python3 tools/probe_rung_b.py            # print both transcripts
    python3 tools/probe_rung_b.py --check    # exit 1 if either observation has changed

The probe is built from `examples/rung-c/report.json` and changed in two fields only, so that
whatever the validator says is about the rung and not about the rest of the report:

    probe B1  rung.claimed = "B"; units k = N = 263; correlation.se_basis = "cluster";
              one cell at rate 0.956; no cluster table.
              These are the inputs `spec/rungs.md` §3 names, and nothing else.

    probe B2  the same report, plus the standard error the rung is built on,
              `correlation.se_clust = 0.01148` (= (0.978 - 0.933)/2/1.96).

B1 answers a question about implementation: when a report declares Rung B and supplies the three
inputs the spec lists, does the validator walk the Rung B path? B2 answers a question about the
schema: is there any field in which `SE_clust` — the only input Rung B adds — can be written down?

The values are exhibit values. They resemble a real release's numbers because a probe that is
arithmetically impossible is easy to dismiss; they are not a claim by, or about, any release.
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "examples" / "rung-c" / "report.json"
VALIDATOR = ROOT / "tools" / "validate.py"


def build() -> tuple[dict, dict]:
    doc = json.loads(BASE.read_text(encoding="utf-8"))
    doc["rung"] = {"claimed": "B",
                   "estimator": "cluster-robust mean with a delta-method interval on the log ratio"}
    doc["units"] = {"N": 263, "k": 263, "declared_cells": 1}
    doc["correlation"] = {"se_basis": "cluster"}
    doc["cells"] = [{"cell": "suite", "n": 263, "successes": 251, "rate": 0.956}]
    doc["clusters"] = []
    with_se = copy.deepcopy(doc)
    with_se["correlation"]["se_clust"] = 0.01148
    return doc, with_se


def run(doc: dict) -> str:
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
        json.dump(doc, fh)
        path = fh.name
    out = subprocess.run([sys.executable, str(VALIDATOR), path],
                         capture_output=True, text=True, cwd=str(ROOT))
    Path(path).unlink()
    return out.stdout + out.stderr


def main() -> int:
    b1, b2 = build()
    t1, t2 = run(b1), run(b2)

    # The observations this probe exists to pin. Each is a sentence about the standard, so each
    # is asserted rather than described: a comment that drifts from the tool is not evidence.
    observations = [
        ("B1 is REJECTED at rung B", t1.startswith("REJECTED"),
         "a rung-B report with the spec's three inputs does not pass"),
        ("B1 blocks on ERS-2 R-2.3", "ERS-2 R-2.3" in t1 and "no cluster table" in t1,
         "the blocker is a cluster table, which is Rung A-'s artifact and not Rung B's"),
        ("B1 computes no effective size", "n_eff" not in t1 and "ESS" not in t1,
         "the number Rung B exists to produce is never produced: the guard is unreachable"),
        ("B2 rejects the standard error field", "se_clust' was unexpected" in t2,
         "Rung B's only added input has no field in the schema"),
        # The fifth observation is about the implementation rather than a transcript, because the
        # question it answers is whether `ESS` could be computed from a published standard error at
        # all. Neither half of the answer is enough on its own: a name absent from the source might be
        # computed under an alias, and a schema that refuses a field says nothing about the rules.
        # The conjunction is the claim — the schema refuses the only field that could carry the input
        # (B2), and no rule reads that name — so no input reaches a computation, at any rung. That is
        # what makes Finding B latent rather than live, and what the issue body must say instead of
        # implying a test that was run.
        ("the field rung B names is refused by the schema and unread by the validator",
         ("se_clust' was unexpected" in t2) and ("se_clust" not in VALIDATOR.read_text(encoding="utf-8")),
         "the schema refuses the field, so no report can carry it; the source never reads the name, so no rule looks for it"),
    ]
    bad = 0
    for name, ok, why in observations:
        print(("  ok   " if ok else "  FAIL ") + name + " — " + why)
        bad += 0 if ok else 1

    if "--check" in sys.argv:
        if bad:
            print(f"\n{bad} observation(s) no longer hold: the rung-B path moved", file=sys.stderr)
            return 1
        print("\nrung-B probe holds: the level is unreachable, and its input has no field")
        return 0

    print("\n--- probe B1: rung B with the spec's inputs, no cluster table " + "-" * 12)
    print(t1.rstrip())
    print("\n--- probe B2: the same report plus SE_clust = 0.01148 " + "-" * 22)
    print(t2.rstrip())
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
