#!/usr/bin/env bash
# The write-side tool, checked the way the read side is checked: by what it refuses to write.
#
# The point of these assertions is not that init_report.py runs -- it is that the file it writes is
# empty where the release has to decide, never plausible, and that the list it prints is the same
# list the validator blocks on. A write-side tool that emitted a filled-in report would be a
# template, and this repository would be the seventh one.
set -euo pipefail
PASSES=0
ok() { echo "PASS: $1"; PASSES=$((PASSES + 1)); }
cd "$(dirname "$0")/.."

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

IDENT=(--cells tests/fixture/cells.csv
       --name "Example benchmark (illustrative, not a real release)"
       --url https://example.org/ers-example
       --release-id 2026-12-24-example
       --release-date 2026-12-24
       --commit 0000000000000000000000000000000000000000)

python3 tools/init_report.py "${IDENT[@]}" --out "$WORK/init.json" > "$WORK/init.log"

# 1. A skeleton is not a compliant report, and it says so by failing the read-side check.
if python3 tools/validate.py "$WORK/init.json" --quiet; then
  echo "FAIL: the skeleton passed the validator; an empty report is not ACCEPTED" >&2; exit 1
fi
ok "a fresh skeleton is REJECTED"

# 2. Nothing is invented: no sha256, and the only 40-hex string is the commit the caller supplied.
sha=$( { grep -oE '[0-9a-f]{64}' "$WORK/init.json" || true; } | wc -l | tr -d ' ')
commit=$( { grep -oE '[0-9a-f]{40}' "$WORK/init.json" || true; } | wc -l | tr -d ' ')
if [ "$sha" -ne 0 ] || [ "$commit" -ne 1 ]; then
  echo "FAIL: the skeleton invents evidence: sha256 x$sha, 40-hex x$commit (expected 0 and 1)" >&2
  exit 1
fi
ok "no hash, no date and no number the tool was not given"

# 3. Closure: the emitted key set is a subset of the accepted Rung C example, so 0.11.0's closure
#    holds for a generated report and not only for a hand-written one.
python3 - "$WORK/init.json" <<'PY'
import json, sys
def keys(node, prefix=""):
    out = set()
    if isinstance(node, dict):
        for k, v in node.items():
            path = f"{prefix}.{k}" if prefix else k
            out.add(path); out |= keys(v, path)
    elif isinstance(node, list):
        for item in node:
            out |= keys(item, prefix)
    return out
new, old = keys(json.load(open(sys.argv[1]))), keys(json.load(open("examples/rung-c/report.json")))
extra = sorted(new - old)
if extra:
    raise SystemExit("FAIL: emitted keys outside the accepted set: " + ", ".join(extra))

PY
ok "every emitted key is one the accepted example already carries"

# 4. Distance to accepted: the rules --check prints are exactly the rules the validator fires.
python3 tools/init_report.py --check "$WORK/init.json" > "$WORK/check.log" || true
python3 tools/validate.py "$WORK/init.json" > "$WORK/validate.log" || true
python3 - "$WORK/check.log" "$WORK/validate.log" <<'PY'
import re, sys
rule = re.compile(r"R-[\w.]+")
state = re.compile(r"\[\s*(fail|incomplete|missing)\]")
row = re.compile(r"^\s+ERS-\d+\s+(R-[\w.]+)\s+\[")
check = {m for line in open(sys.argv[1]) for m in row.findall(line)}
real = {m for line in open(sys.argv[2]) if state.search(line) for m in rule.findall(line)}
if not real:
    raise SystemExit("FAIL: the validator fired nothing; the fixture moved")
if check != real:
    raise SystemExit(f"FAIL: --check says {sorted(check)}; the validator says {sorted(real)}")

PY
ok "the rules --check prints are the rules the validator fires"

# 5. No holes: every empty field the skeleton leaves has a rule that fires for it.
if grep -q "no rule fired for it" "$WORK/check.log"; then
  echo "FAIL: --check reports a field with no rule behind it" >&2
  grep -A5 "no rule fired" "$WORK/check.log" >&2
  exit 1
fi
ok "no empty field is left unaccounted for by a rule"

# 6. Vacuity is disclosed rather than exploited: an accepted skeleton must say which clauses it
#    leaves with nothing to check.
for clause in "ERS-6" "ERS-7" "ERS-11" "ERS-12" "ERS-13"; do
  grep -q "vacuous until you declare it -- $clause" "$WORK/init.log" || {
    echo "FAIL: vacuity for $clause is not disclosed" >&2; exit 1; }
done
ok "all five conditional clauses are printed as vacuous, not hidden"

# 6b. The per-clause tally is generated from the findings, so a table quoted in a document cannot
#     disagree with the summary line it sits next to.
python3 tools/validate.py "$WORK/init.json" --table > "$WORK/table.md" 2>/dev/null || true
python3 - "$WORK/table.md" "$WORK/init.json" <<'PYEOF'
import json, re, sys
table = open(sys.argv[1]).read()
rows = [l for l in table.splitlines() if l.startswith("| ERS-")]
total = re.search(r"= (\d+) rows over (\d+) clauses", table)
if not rows or not total:
    print("FAIL: --table printed no tally", file=sys.stderr); raise SystemExit(1)
out = json.loads(__import__("subprocess").run(
    [sys.executable, "tools/validate.py", sys.argv[2], "--json"],
    capture_output=True, text=True).stdout)
if int(total.group(1)) != len(out["findings"]):
    print(f"FAIL: table says {total.group(1)} rows, findings say {len(out['findings'])}", file=sys.stderr)
    raise SystemExit(1)
if int(total.group(2)) != len({f["clause"] for f in out["findings"]}) or len(rows) != int(total.group(2)):
    print("FAIL: table's clause count disagrees with its own rows", file=sys.stderr); raise SystemExit(1)
PYEOF
ok "the row tally is generated from the findings and closes against them"

# 7. Golden: with the values an author already has, the same tool yields ACCEPTED -- the same
#    verdict the packaged example gets, though not the same numbers (the example declares
#    claims_tests and annotation, so two clauses are checked there and vacuous here).
python3 tools/init_report.py "${IDENT[@]}" --evidence tests/fixture/init-evidence.json \
  --out "$WORK/gold.json" > /dev/null
python3 tools/validate.py "$WORK/gold.json" > "$WORK/gold.log"
grep -q "^ACCEPTED" "$WORK/gold.log" && grep -q "0 not satisfied" "$WORK/gold.log" || {
  echo "FAIL: filled-in skeleton does not reach the example's verdict" >&2
  cat "$WORK/gold.log" >&2; exit 1; }
if ! grep -q "^wrote .*0 field(s) still empty" <(python3 tools/init_report.py "${IDENT[@]}" \
     --evidence tests/fixture/init-evidence.json --out "$WORK/gold2.json"); then
  echo "FAIL: evidence left a field empty" >&2; exit 1
fi
ok "evidence in, ACCEPTED out: the example's verdict, not its numbers, and no field left empty"

echo "init_report: $PASSES checks pass, each one asserting a property of a written file"
