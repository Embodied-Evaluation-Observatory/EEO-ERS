#!/usr/bin/env bash
# Self-test for the EEO-ERS validator. Regenerates the synthetic release, runs the
# validator on every golden case, and fails if any verdict drifts from the expected one.
#
# The point of the rejected cases is that each one fails for exactly one clause:
# a validator that cannot reproduce those failures is only spell-checking.
set -euo pipefail
cd "$(dirname "$0")/.."

python3 tools/gen_matrix.py >/dev/null
python3 tests/fixture/generate.py

fail=0
python3 - <<'PY'
import json, subprocess, sys
from pathlib import Path
expected = json.loads(Path("tests/golden/expected.json").read_text())
bad = 0
for name, want in expected.items():
    p = Path("tests/golden") / name / "report.json"
    r = subprocess.run([sys.executable, "tools/validate.py", str(p), "--json"],
                       capture_output=True, text=True)
    got = json.loads(r.stdout)["verdict"]
    mark = "ok  " if got == want else "FAIL"
    if got != want:
        bad += 1
    failing = [f for f in json.loads(r.stdout)["findings"] if f["status"] in ("fail", "missing", "incomplete")]
    why = failing[0]["clause"] + " " + failing[0]["rule"] if failing else "-"
    print(f"  {mark} {name:<32} expected {want:<9} got {got:<9} {why}")
print("PASS: validator reproduces every golden verdict" if not bad else f"FAIL: {bad} case(s) drifted")
sys.exit(1 if bad else 0)
PY
fail=$?

# matrix must be reproducible from the clause table
if git rev-parse --git-dir >/dev/null 2>&1; then
  if ! git diff --quiet -- spec/matrix.md 2>/dev/null; then
    echo "FAIL: spec/matrix.md is stale; run tools/gen_matrix.py"
    fail=1
  fi
fi
exit $fail
