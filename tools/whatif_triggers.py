#!/usr/bin/env python3
"""What if omitting `claims_tests` or `annotation` were a rejection instead of a satisfaction?

A dry run for the design question in issue "ERS-6 and ERS-7: should an absent claim be a required
declaration". It does not change the schema, the validator or any report: it reads reports, asks the
validator for a verdict, and reports the ones whose ACCEPTED verdict rests on a field being absent.

    python3 tools/whatif_triggers.py --report my-report.json
    python3 tools/whatif_triggers.py --corpus            # the reports this repository can see

The reading is deliberately narrow: a report that declares the field (even negatively) is not
counted, and neither is a report that is already REJECTED — the question is how many releases that
pass today would stop passing, which is the migration cost of the proposal and nothing else.
"""
from __future__ import annotations

import argparse
import glob
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VALIDATOR = ROOT / "tools" / "validate.py"
FIELDS = ("claims_tests", "annotation")


def verdict_of(path: Path) -> tuple[str, list[str]]:
    """Return (verdict, fields absent) for one report."""
    doc = json.loads(path.read_text(encoding="utf-8"))
    out = subprocess.run([sys.executable, str(VALIDATOR), str(path), "--json"],
                         capture_output=True, text=True)
    if out.returncode == 2:
        return "UNREADABLE", []
    verdict = json.loads(out.stdout)["verdict"]
    absent = [f for f in FIELDS if not doc.get(f)]
    return verdict, absent


def report(paths: list[Path]) -> int:
    rows = [(p, *verdict_of(p)) for p in paths]
    accepted = [r for r in rows if r[1] == "ACCEPTED"]
    flip = [r for r in accepted if r[2]]
    width = max((len(str(p)) for p in paths), default=10)
    for p, verdict, absent in rows:
        mark = "would flip" if (verdict == "ACCEPTED" and absent) else ""
        print(f"  {str(p):<{width}}  {verdict:<10} {','.join(absent) or '-':<22} {mark}")
    print(f"\n  {len(accepted)} of {len(rows)} report(s) are ACCEPTED")
    print(f"  {len(flip)} of them would flip to REJECTED if omission stopped satisfying the clause")
    if not flip:
        print("  (an empty set here is a fact about this corpus, not about the field: every report "
              "this repository carries was generated with both blocks present)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--report", action="append", default=[], help="a report to test (repeatable)")
    ap.add_argument("--corpus", action="store_true", help="every report in this repository")
    args = ap.parse_args(argv)
    paths = [Path(p) for p in args.report]
    if args.corpus:
        paths += [Path(p) for p in sorted(glob.glob(str(ROOT / "tests/golden/*/report.json")))]
        paths += [Path(p) for p in sorted(glob.glob(str(ROOT / "examples/*/*.json")))]
    if not paths:
        ap.error("give --report or --corpus")
    return report(paths)


if __name__ == "__main__":
    raise SystemExit(main())
