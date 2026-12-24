#!/usr/bin/env bash
# The status page is derived, and every rule it claims is tested by trying to break it: a self claim
# never counts, an editor never attests externality, an account fact is required for an outside
# review, a review without a disposition is not a claim, an ineligible series is not "elect draft",
# and an election of 1.0 with no basis is refused.
set -euo pipefail
cd "$(dirname "$0")/.."

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
TODAY=2026-12-24
pass=0

ok() { pass=$((pass + 1)); echo "PASS: $1"; }
fail() { echo "FAIL: $1" >&2; exit 1; }

mutate() {  # mutate <name> <python statements operating on `doc`>
  python3 - "$WORK/$1.json" "$2" <<'PY'
import json, pathlib, sys
doc = json.loads(pathlib.Path("status.json").read_text())
exec(sys.argv[2])
pathlib.Path(sys.argv[1]).write_text(json.dumps(doc))
PY
}

# 1. The committed page is exactly what the committed claims produce.
python3 tools/gen_status.py --check > /dev/null || fail "STATUS.md is stale against status.json"
ok "STATUS.md is generated from status.json, not typed"

# 2. Today's claims meet branch B on the date of the last disposition, and the page says so.
grep -q "Eligible via B\*\* on 2026-12-22; elect draft until the technical report is posted" STATUS.md \
  || fail "branch B is not the rendered state"
if grep -q "Not eligible" STATUS.md; then fail "the page still claims ineligibility"; fi
ok "branch B is met on its earliest disposition, and the line names what the election waits for"

# 3. A self claim stays on the page and is excluded from the count.
grep -q "| adoption-archive-2026-12-07 | adoption |" STATUS.md || fail "the self claim was deleted"
grep -q "| A — external adoption | no |" STATUS.md || fail "a self adoption was counted as branch A"
ok "a self claim is listed, explained and not counted"

# 4. An editor cannot attest externality.
mutate editor "doc['claims'][1]['by'] = 'JiaxiLEE622'; doc['claims'][1]['reviewer'] = 'JiaxiLEE622'"
if python3 tools/gen_status.py --claims "$WORK/editor.json" --out "$WORK/x.md" --today "$TODAY" \
     2> "$WORK/err"; then
  fail "an editor was allowed to attest externality"
fi
grep -q "an editor cannot attest externality" "$WORK/err" || fail "refusal did not name the reason"
ok "an editor cannot attest externality, and the refusal says why"

# 5. Externality is an account fact: without it, the claim is refused.
mutate noassoc "doc['claims'][1].pop('association')"
if python3 tools/gen_status.py --claims "$WORK/noassoc.json" --out "$WORK/x.md" --today "$TODAY" \
     2> "$WORK/err2"; then
  fail "an external review without an account-level fact was accepted"
fi
grep -q "association must be NONE" "$WORK/err2" || fail "refusal did not name the field"
ok "an outside review without author_association NONE is refused"

# 6. A review with no disposition is not a claim.
mutate nodisp "doc['claims'][1].pop('disposition')"
if python3 tools/gen_status.py --claims "$WORK/nodisp.json" --out "$WORK/x.md" --today "$TODAY" \
     2> "$WORK/err3"; then
  fail "a review nobody dispositioned was counted"
fi
grep -q "counts only when it was dispositioned" "$WORK/err3" || fail "refusal did not name the rule"
ok "a review without a disposition is refused, not counted"

# 7. Ineligibility and a signed draft are different sentences.
mutate inelig "doc['claims'] = [c for c in doc['claims'] if c['relation'] == 'self']"
python3 tools/gen_status.py --claims "$WORK/inelig.json" --out "$WORK/inelig.md" --today "$TODAY" > /dev/null
grep -q "Not eligible yet\*\*; draft, by ineligibility" "$WORK/inelig.md" \
  || fail "ineligibility rendered as a signed election"
ok "an ineligible series says 'draft, by ineligibility', not 'elect draft'"

# 8. An election of 1.0 with no eligibility is refused; with eligibility it is rendered as signed.
mutate one0 "doc['election']['state'] = '1.0'; doc['claims'] = [c for c in doc['claims'] if c['relation'] == 'self']"
if python3 tools/gen_status.py --claims "$WORK/one0.json" --out "$WORK/v.md" --today "$TODAY" \
     2> "$WORK/err4"; then
  fail "1.0 was declared with no eligibility"
fi
grep -q "without eligibility is a claim with no basis" "$WORK/err4" || fail "refusal did not say why"
mutate one0ok "doc['election']['state'] = '1.0'"
python3 tools/gen_status.py --claims "$WORK/one0ok.json" --out "$WORK/ok.md" --today "$TODAY" \
  > /dev/null  # branch B is met in the committed claims
grep -q "elect 1.0, signed by" "$WORK/ok.md" || fail "an eligible 1.0 did not render as signed"
ok "1.0 is refused without eligibility and rendered as signed with it"

# 9. Branch B is dated by the earliest disposition: one review suffices, a later one does not
#    postpone the date the criterion was met.
mutate earlier "doc['claims'][1]['disposition']['on'] = '2026-12-20'"
python3 tools/gen_status.py --claims "$WORK/earlier.json" --out "$WORK/early.md" --today "$TODAY" > /dev/null
grep -q "Eligible via B\*\* on 2026-12-20" "$WORK/early.md" || fail "B was dated by max, not min"
ok "branch B is dated by the earliest qualifying disposition"

# 10. When the condition an election waits for lands on the record, the signature is stale and the
#     generator refuses to render it.
mutate stale "doc['claims'].append({'id': 'delivery-rationale-doi', 'kind': 'delivery', 'what': 'report posted', 'by': 'Embodied Evaluation Observatory', 'relation': 'self', 'evidence': 'https://doi.org/10.5281/zenodo.00000000', 'on': '2026-12-24'})"
if python3 tools/gen_status.py --claims "$WORK/stale.json" --out "$WORK/stale.md" --today "$TODAY" \
     2> "$WORK/err5"; then
  fail "a satisfied waiting condition left the election signed"
fi
grep -q "the signed sentence is stale" "$WORK/err5" || fail "refusal did not name the staleness"
ok "an election whose waiting condition is on the record is refused as stale"

echo "status: $pass checks pass, each one a rule the generator refuses to break"
