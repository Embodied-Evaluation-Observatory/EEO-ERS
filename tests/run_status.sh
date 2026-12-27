#!/usr/bin/env bash
# The status page is derived, and every rule it claims is tested by trying to break it: a self claim
# never counts, an editor never attests externality, an account fact is required for an outside
# review, a review without a disposition is not a claim, an ineligible series is not "elect draft",
# and an election of 1.0 with no basis is refused.
set -euo pipefail
cd "$(dirname "$0")/.."

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
TODAY=2026-12-25
pass=0

CHECKS=()
ok() { pass=$((pass + 1)); CHECKS+=("$1"); echo "PASS: $1"; }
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
# `--today` is pinned for the same reason the mutations pass it: the runner's clock is UTC and the
# signature carries the signer's local date, so a date fixed at 23:00 in UTC+8 is "in the future" on
# a UTC runner for the next eight hours. That is a property of the runner, not of the claim.
python3 tools/gen_status.py --check --today "$TODAY" > /dev/null \
  || fail "STATUS.md is stale against status.json, or the claims were refused (the reason is above)"
ok "STATUS.md is generated from status.json, not typed"

# 2. Today's claims meet branch B on the date of the last disposition, and the page says so.
grep -q "Eligible via B\*\* on 2026-12-22; elect 1.0, delivery-rationale-doi met on 2026-12-25, signed by Embodied Evaluation Observatory on 2026-12-25" STATUS.md \
  || fail "branch B is not the rendered state, or the election is not the one that was signed"
if grep -q "Not eligible" STATUS.md; then fail "the page still claims ineligibility"; fi
ok "branch B is met on its earliest disposition, and the line carries the 1.0 election"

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
mutate inelig "doc['claims'] = [c for c in doc['claims'] if c['relation'] == 'self']; doc['election'] = {'state': 'draft', 'governs': '1.0.0', 'reason': 'a draft with nothing to point at', 'signed_by': 'Embodied Evaluation Observatory', 'on': '2026-12-25'}"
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
grep -q "elect 1.0, delivery-rationale-doi met on 2026-12-25, signed by" "$WORK/ok.md" \
  || fail "an eligible 1.0 did not render as a signed sentence with its claim"
ok "1.0 is refused without eligibility and rendered as signed with it"

# 9. Branch B is dated by the earliest disposition: one review suffices, a later one does not
#    postpone the date the criterion was met.
mutate earlier "doc['claims'][1]['disposition']['on'] = '2026-12-20'"
python3 tools/gen_status.py --claims "$WORK/earlier.json" --out "$WORK/early.md" --today "$TODAY" > /dev/null
grep -q "Eligible via B\*\* on 2026-12-20" "$WORK/early.md" || fail "B was dated by max, not min"
ok "branch B is dated by the earliest qualifying disposition"

# 10. When the condition an election waits for lands on the record, the signature is stale and the
#     generator refuses to render it.
mutate stale "doc['election'] = {'state': 'draft', 'governs': '1.0.0', 'until': 'the technical report is posted where a reader can cite it (review by 2027-01-31)', 'until_claim': 'delivery-rationale-doi', 'reason': 'the reason 1.0 would have to replace', 'signed_by': 'Embodied Evaluation Observatory', 'on': '2026-12-24'}"
if python3 tools/gen_status.py --claims "$WORK/stale.json" --out "$WORK/stale.md" --today "$TODAY" \
     2> "$WORK/err5"; then
  fail "a satisfied waiting condition left the election signed"
fi
grep -q "the signed sentence is stale" "$WORK/err5" || fail "refusal did not name the staleness"
ok "an election whose waiting condition is on the record is refused as stale"

# 11. A delivery claim is on the page with what it delivered, and it moves no branch: posting the
#     report is not an adoption by an outside organisation, and it is not a review.
grep -q "| delivery-rationale-doi | delivery |" STATUS.md || fail "the delivery claim is not listed"
grep -q "the technical report, posted at a citable DOI" STATUS.md \
  || fail "the delivery row does not say what was delivered"
grep -q "| A — external adoption | no |" STATUS.md || fail "a self delivery was counted as branch A"
ok "a delivery claim is listed with its subject and counts toward no branch"

# 12. The signature governs the release this tree is; a page naming another series is a page about a
#     different artifact. The comparison is on major.minor because an election decides a transition
#     (0.11 -> 1.0) and not the patches inside the transition's series: a 1.0.1 that answers four
#     attacks is still the release that signature made possible, and re-signing it for a patch would
#     be a status act disguised as bookkeeping. A page naming 0.11 or 1.1 still fails here.
python3 - <<'PY' || fail "the election governs a series other than VERSION's"
import json, pathlib, sys
doc = json.loads(pathlib.Path("status.json").read_text())
series = lambda v: ".".join(v.strip().split(".")[:2])
governs = doc["election"].get("governs", "")
sys.exit(0 if series(governs) == series(pathlib.Path("VERSION").read_text()) else 1)
PY
grep -q "governing 1.0.0 (a status transition: its scope is the 1.0 series" STATUS.md \
  || fail "the page does not say the signature's scope is the series"
ok "the election governs the series VERSION names, and the page says so"

# 12b. Both directions of that scope are refusals, not assertions. A signature naming the previous
#      series and one naming the next series must each be refused by the generator, so that the
#      narrowed comparison above is a rule the tool possesses rather than a sentence this file
#      believes: a page naming 0.11 would be about the draft series, one naming 1.1 about a release
#      nobody signed.
mutate series011 "doc['election']['governs'] = '0.11.0-draft'"
mutate series11  "doc['election']['governs'] = '1.1.0'"
if python3 tools/gen_status.py --claims "$WORK/series011.json" --out "$WORK/x.md" \
     --today "$TODAY" 2> "$WORK/err9"; then
  fail "an election governing the previous series rendered"
fi
grep -q "a series other than this tree" "$WORK/err9" || fail "refusal did not name the series"
if python3 tools/gen_status.py --claims "$WORK/series11.json" --out "$WORK/x.md" \
     --today "$TODAY" 2> "$WORK/err10"; then
  fail "an election governing a future series rendered"
fi
grep -q "a series other than this tree" "$WORK/err10" || fail "refusal did not name the series"
ok "an election governing 0.11 or 1.1 is refused, and the refusal names the series"

# 13. An election of 1.0 names the claim it stands on: an anonymous 1.0 is a number without a fact.
mutate nomet "doc['election'].pop('met_claim')"
if python3 tools/gen_status.py --claims "$WORK/nomet.json" --out "$WORK/x.md" --today "$TODAY" \
     2> "$WORK/err6"; then
  fail "an election of 1.0 with no claim behind it rendered"
fi
grep -q "must name the claim it stands on" "$WORK/err6" || fail "refusal did not name the field"
mutate ghost "doc['election']['met_claim'] = 'a-claim-nobody-made'"
if python3 tools/gen_status.py --claims "$WORK/ghost.json" --out "$WORK/x.md" --today "$TODAY" \
     2> "$WORK/err7"; then
  fail "an election cited a claim that is not on the record"
fi
grep -q "is not on the record" "$WORK/err7" || fail "refusal did not say the claim is missing"
ok "1.0 refuses to be signed without a claim on the record"

# 14. The claim it stands on cannot be met after the sentence that cites it.
mutate future "doc['election']['on'] = '2026-12-24'"
if python3 tools/gen_status.py --claims "$WORK/future.json" --out "$WORK/x.md" --today "$TODAY" \
     2> "$WORK/err8"; then
  fail "a claim met after the signature was accepted"
fi
grep -q "after the signature" "$WORK/err8" || fail "refusal did not name the ordering"
ok "a claim met after the signature is refused, not read backwards"

# The count is printed with the names that make it up, so a reader checks the number against the list
# rather than against a sentence about the list. A patch that adds a check gets a longer list, not a
# larger integer in prose.
echo "status: $pass checks pass, each one a rule the generator refuses to break"
i=0
for c in "${CHECKS[@]}"; do i=$((i + 1)); printf '  %2d. %s\n' "$i" "$c"; done
