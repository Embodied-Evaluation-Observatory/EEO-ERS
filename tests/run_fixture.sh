#!/usr/bin/env bash
# Self-test for the EEO-ERS validator. Regenerates the synthetic fixtures, runs the
# validator on every golden case, and fails if a verdict, or the set of clauses that
# blocks it, drifts from the expected one.
#
# The rejected cases exist to show that each clause can reject on its own: a case
# passes only if every clause that fires is one the case was built to trigger. A
# validator that rejects the right file for the wrong clause still grades as a
# failure here, because a rejection that names the wrong clause teaches the wrong
# thing to whoever reads it.
set -euo pipefail
cd "$(dirname "$0")/.."

# Six expected sets carry R-SCHEMA, so without this dependency the suite reports drift in the
# fixtures when the real cause is a missing package. Say which it is, before running a case.
python3 -c 'import jsonschema' 2>/dev/null || {
  echo "FAIL: jsonschema is not installed; the golden set asserts R-SCHEMA, so this suite cannot" >&2
  echo "      mean anything without it. Install it: python3 -m pip install jsonschema" >&2
  exit 2
}

python3 tools/gen_matrix.py >/dev/null
python3 tests/fixture/generate.py

fail=0
python3 - <<'PY'
import json, subprocess, sys
from pathlib import Path
expected = json.loads(Path("tests/golden/expected.json").read_text())
bad = 0
for name, spec in expected.items():
    want = spec["verdict"]
    want_clauses = spec.get("blocking", [])
    p = Path("tests/golden") / name / "report.json"
    r = subprocess.run([sys.executable, "tools/validate.py", str(p), "--json"],
                       capture_output=True, text=True)
    if r.returncode == 2:
        print(f"  FAIL {name:<30} validator could not read the report: {r.stderr.strip()[:90]}")
        bad += 1
        continue
    out = json.loads(r.stdout)
    got = out["verdict"]
    got_clauses = out["blocking_clauses"]
    # ACCEPTED cases assert their warnings too: "nothing blocked it" must not be the only
    # meaning of a pass, or a compliant-but-warned release looks identical to a clean one.
    got_warn = sorted({f["clause"] for f in out["findings"] if f["status"] == "warning"})
    want_warn = sorted(spec.get("warnings", []))
    # The rule that fired, not only the clause: 0.10.1 exists because three requirements were
    # declared and unenforced, so a case that rejects for the right clause on the wrong rule (a
    # bare R-SCHEMA where a named R-12.x should have been printed) is the regression to catch.
    got_rules = sorted({f["rule"] for f in out["findings"]
                        if f["status"] in ("fail", "missing", "incomplete")})
    want_rules = sorted(spec.get("rules", []))
    ok = (got == want) and (got_clauses == want_clauses) and (got_warn == want_warn) \
        and (got_rules == want_rules)
    if want_warn or got_warn:
        print(f"       warnings {','.join(got_warn) or '-'} (expected {','.join(want_warn) or '-'})")
    if got_rules != want_rules:
        print(f"       rules {','.join(got_rules) or '-'} (expected {','.join(want_rules) or '-'})")
    if not ok:
        bad += 1
    mark = "ok  " if ok else "FAIL"
    print(f"  {mark} {name:<30} {got:<9} blocking {','.join(got_clauses) or '-':<10} "
          f"(expected {want}, {','.join(want_clauses) or '-'})")
    for f in out["findings"]:
        if f["status"] in ("fail", "missing", "incomplete"):
            print(f"        {f['clause']} {f['rule']}: {f['message'][:110]}")
print("PASS: verdicts, blocking clauses and rule IDs all reproduce" if not bad
      else f"FAIL: {bad} case(s) drifted in verdict, clause or rule ID")
sys.exit(1 if bad else 0)
PY
fail=$?

python3 tests/ers13_probe.py
fail=$(( fail + $? ))
python3 tests/field_crosscheck.py
fail=$(( fail + $? ))
python3 tests/test_grid_arithmetic.py
fail=$(( fail + $? ))

# matrix must be reproducible from the clause table: regenerate to a scratch file and
# compare with the committed one, so the check does not depend on the working tree state
tmp=$(mktemp)
python3 tools/gen_matrix.py --out "$tmp" >/dev/null 2>&1 || python3 tools/gen_matrix.py >/dev/null
if [ -s "$tmp" ]; then
  if ! diff -q "$tmp" spec/matrix.md >/dev/null; then
    echo "FAIL: spec/matrix.md is stale; run python3 tools/gen_matrix.py"
    fail=1
  fi
else
  echo "FAIL: tools/gen_matrix.py did not produce a matrix"
  fail=1
fi
rm -f "$tmp"

# Fixture bytes travel through patches and mailers, and a carriage return survives neither:
# `git am` strips it, so a CRLF fixture arrives here with different bytes than it left with,
# and the manifest hash catches it only after the fact. The fixtures are line-ending free of
# CR by construction; refuse a tree where one has crept back in.
if python3 - <<'EOF'
import sys
from pathlib import Path
bad = [p for p in Path("tests/golden").rglob("*") if p.is_file() and b"\r" in p.read_bytes()]
for p in bad:
    print(f"FAIL: carriage return in {p}; fixtures are LF-only so they survive git am")
sys.exit(1 if bad else 0)
EOF
then :; else fail=1; fi
python3 tools/gen_counts.py --check || fail=1
python3 tools/gen_manifest.py --check || fail=1
exit $fail
