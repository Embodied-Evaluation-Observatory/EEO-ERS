# Changelog — EEO-ERS

Clause numbers are permanent. Every entry names the clause IDs it touches, so a reader
citing `ERS-2` can find every change that clause ever had. The 0.9 series is a draft;
amendments are made in place only while the series is draft, and each one is recorded here
against its clause.

## 1.0.2, 2026-12-29 — where a correction is recorded, and three mislabelled exhibits in 1.0.1

**A defect is filed by what it is a defect in, and both files are permanent.** A defect on the
normative surface — a clause, `clauses.json`, the schema, the validator, a rung's reachability — takes
a `D` number in the ledger and an issue on the tracker. A defect in how a *reading* of that surface
states its evidence — a command that does not reproduce the sentence it stands for, a rejection cited
one section away from what it proves — is corrected here, in the entry after the version that shipped
it, and takes no `D` number. The distinction is the surface, not the durability: both are recorded forever,
and neither is retracted by being corrected. Issue #3 set the precedent (accepted as a documentation
defect, answered, not numbered); this entry applies it to a file we shipped ourselves, and writes the
criterion down so the next case does not need a ruling.

**Class: patch — this release 1.0.2 moves a tool and a document, not a clause.** No
clause, threshold, schema field, validator rule, fixture verdict or acceptance-set row changes.
Against the deposited 1.0.1, measured rather than asserted:

```
$ python3 tools/acceptance_delta.py --all --base-rev v1.0.1
ok    fields           0 field(s) in clauses.json absent from the schema
ok    fields-base      0 field(s) in clauses.json absent from the schema
ok    orphans          0 new, 0 stale; debt 19 (printed with the version)
ok    closure-policy   32 closed + 3 open = 35 data objects; 2 non-data nodes
ok    closure-delta    0 closed, 0 reopened, 0 added, 0 removed
ok    params           6/12 printed in their clause
ok    prose-fields     0 field(s) named in prose and absent from the table
ok    structure        0 closure hunk(s), 0 field hunk(s), validator unchanged
ok    probes           0 probe(s)
ok    field-witnesses  0 witness(es) for this delta, 1 already spent at the base
        triple.attribution = whole-system: REJECTED -> REJECTED (already rejected at base; the witness belongs to an earlier release)
ok    replay           30 case(s), 0 drifted
```

Zero rows, zero hunks: a patch that claims to change nothing on the verification surface prints that,
and the claim is the printed block. `VERSION` moves at the tag, not here.

**`ref_lint` gains a path branch, and the branch prints its own boundary.** An identifier that
resolves is half of a citation a reader can follow; the other half is a file that exists. The rule:
a repository-relative path written in backticks, under `readings|spec|schema|tools|tests|examples|
scripts`, ending `.md|.json|.py|.sh|.csv` — 196 references at `181ab0d`, 2 of them
missing. The count at this commit is whatever the tool prints when you run it: the number is an
output, never a sentence, so it cannot be older than the tree it describes. **The count
is printed with the rule's scope, including what it cannot see** (root-level files, `.github/`, paths
outside backticks), because a number without its boundary reads as "every path resolves", which is
the defect this check exists to fix, one level up. The three kinds of finding — a dangling identifier, an unverifiable quotation, a path that resolves
to nothing — print under one heading, `msg` and `scope` once, then each list; a failing run can no
longer show its paths without its boundary, which is the shape this entry is about. The scope
sentence carries two further boundaries a reader would otherwise have to infer: the backtick span
must be the path alone (a command line containing one is out), and `--ids-only` skips this branch
entirely, so such a run says nothing about paths. Findings are named by the path a reader can open
(`readings/phail-multistep-slice.md:69`), not by a basename.

It found two on the first run:

1. `CHANGELOG.md` named a `tools/` path for `field_crosscheck.py`; the file is
   `tests/field_crosscheck.py`. The document now follows reality. Whether the tool belongs in
   `tools/` is a placement question and is left alone: moving it would move `MANIFEST` and every
   reference, which is not this commit's work.
2. `readings/phail-multistep-slice.md` promised a companion reading on the RoboTwin separation —
   a document that exists only in an unpushed patch — and wrote its path as though it shipped. The
   sentence now says the computation is unpublished and quotes no path. The page is generated:
   `tools/phail_audit.py --write` rewrites it, so the correction went into the generator and the page
   was regenerated — a hand edit would have been undone by the next `--write`, the second
   generated-file trap in one commit. The same sentence appears in the outreach draft and the letter
   to the PhAIL authors, neither of which is in this tree — the one place a gate cannot look, and the
   one place a promise matters most. The letter went out before this patch; the copy in hand quotes
   no path, but the sent copy is outside the tree and this entry cannot verify it. The draft was
   corrected in the copy in hand, likewise outside the gate.

The two broken paths are described here rather than retyped: a check that fails on a path cannot be
satisfied by an entry that reproduces it, and the defect was the promise, not the string.

**The RoboTwin reading corrects five earlier draft statements; none is on the normative surface.**
The reading is a measured instance, so it and its derived tables, generator and rendered
console ship in the EEO-Archive findings rather than in this standard repository; the ERS
standard cites the Archive exhibit by its DOI. Each correction went into the Archive generator
and its reading was regenerated rather than hand-edited. The earlier wording circulated in an
unpublished draft and its console page; the permanent record here pairs the draft wording with
what the reading now states.

3. **Design-effect estimand.** The draft fed the 0.92–0.98 task-rate reliability into the design
   effect and quoted a 51-observation effective size. The reading now feeds only the unit-level
   ICC(1) into deff — 0.336 pooled, 0.370 Easy, 0.219 Hard, 0.458 embodiment; the reliability is a
   separate estimand and is not used for the design effect.
4. **Contrast-card estimand label.** The draft labelled ρ on the contrast card as a cluster
   correlation without naming its estimand. The card now names the value as the appendix-K
   cluster ICC(1) beside the number, and keeps the reliability in its own row marked "does not
   feed deff".
5. **Clean-setting component, printed not derived.** The draft back-derived the clean-setting
   component of 91.3 as 92.7 from the randomized component 89.9. The reading quotes the printed
   C2C component 92.8 (Table 8, arXiv:2612.00978v1); the average is not re-split by subtraction.
6. **Count scope.** The draft split the headline into a "12 transcribed pairs" view and the public
   17/3 view, each carrying its own scope note. The reading now transcribes the full 20-pair grid
   and reports 17 separated / 3 unresolved, with 14 surviving one joint Holm family over all 20.
7. **Direction agreement under the null.** The draft described the 44% direction agreement on the
   ACT–DP Easy pair as a near-coin-flip directional result. The pair's interval contains zero
   (Δ +1.7, [−4.1, +7.5]); the near-coin-flip agreement is the expected null signature and is
   recorded as unresolved, not as a directional finding.

8. **PhAIL slice headline: a claim the paper does not make, and two stale figures it carried.**
   The reading labelled the release's own headline as *"video/world models beat LLMs on multi-step
   tasks"* and read the two FLUX-mimic-x / LLM pairs as the pairs behind it. The paper does not
   make that claim. Sec. 5.1 (third bullet) and Table 3 of arXiv:2612.16633v1 state that on the 22
   two- and three-step tasks every autonomous model drops to a calibrated `R_p` in the 7.9–36.6%
   range, with overlapping intervals on small samples; that range is the calibrated headline, not the
   raw `k/n` range in the table (autonomous rows run 0.0–38.9%). The statement is cited to
   Sec. 5.1 / Table 3, and the three pairs are presented as our own reading of the raw `k/n` slice,
   not the paper's headline. The
   human-teleop pair, p = 0.008, is kept only as a count-level separation in this transcription,
   with the unpaired / unequal-task-set and human-row selection limits printed beside it.
   Two stale figures went out in the same pass, because neither was derived from the rows: the old
   "47 to 62" width range omitted the GPT-6 Astra row's 40.89-point bound, and the old "18-point
   difference" matched neither observed gap (13.9 and 4.1 points). A single row's Clopper–Pearson
   width bounds that policy's own rate, not the difference between two policies, so it cannot be
   printed as an interval for the gap. The difference is now bracketed by a Newcombe hybrid Wilson
   interval computed in the generator for each pair (two independent proportions). The verdict
   follows that interval (excludes zero), matching the RoboTwin readout; the Fisher exact p is printed
   beside it as a second test statistic, not as the driver. Fisher is conservative and the Newcombe
   interval near-nominal, so under small counts the two can disagree — a p-driven verdict could print
   "too close to call" for an interval that excludes zero, which is the self-contradiction this rule
   guards against. On these three pairs the interval spans zero for the two FLUX-mimic-x pairs and
   excludes it for the human–FLUX pair.
   Facts that come from the author reply (sent 2026-12-28 author local time, six hours behind
   UTC+8; received 2026-12-29, UTC+8), not from the paper text: the paper's
   reported intervals are posterior (the slice's Clopper–Pearson bounds are our own count bounds,
   already separated from the calibrated `R_p` headline on the companion page); the live table at
   phail.ai/benchmark/droid has added runs since Table 3 and its human row now keeps the best run
   per task, so it will not match this PDF transcription; the signature and other requests were
   declined and are not acted on here.
   The 50-task budget computation the closing paragraph refers to is published separately in the
   EEO-Archive findings; the page quotes neither a path nor a commit for it. The page is generated
   (`tools/phail_audit.py --write`), so the wording changed in the generator and
   the page was regenerated; the three pairs are also written to `readings/data/phail-pairs.csv`, and
   `--check` confirms the pages and CSVs match the script.

9. **README facade: the citation block, licensing example and Versioning prose had not moved since
   the draft series, and the two prose version anchors are now machine-checked.** `bump_version.py`
   asserts the version anchors and machine fields, and `meta_check.py` read those fields and the
   first eight README lines; neither read the prose below the status line. Three README spots lagged
   the release through two tags: the citation block still named version 1.0.0 and its version DOI
   10.5281/zenodo.25611959 (the 1.0.0 deposit), the licensing example still read "reported under
   EEO-ERS 1.0.0", and the Versioning section still described the 0.9/0.10 draft rule in the present
   tense with draft tag examples.
   The Versioning section now states that the draft series closed at 1.0.0 under branch B and that
   released tags are plain semver. The citation block and licensing example are brought to 1.0.1,
   the version this release carries, rather than ahead of it: moving prose to the next version while
   the machine fields still name 1.0.1 would reproduce the same mismatch in reverse, in a window no
   gate reads. The two prose anchors now move with the machine fields in the same `bump_version.py`
   run, and `meta_check.py` asserts the two equal `VERSION`; the status line's deposited-history
   list is exempt, because it names earlier versions and their DOIs on purpose. The normative spec
   headers keep their 1.0-series stamp: no gate reads the spec prose version. The example report
   payloads keep their cited version too, but for a different reason: ERS-10 reads the version
   string and accepts any string in the 1.0 series; it does not pin a sample report to `VERSION` —
   a report cites the version it followed.

**A commit id is a citation too, and the rule is a convention, not an inference.** A 7-to-40
character lowercase-hex token written alone in backticks is treated as a commit id: it must be an
object in this clone and an ancestor of `HEAD`, because a commit reachable from no branch is the same
defect as a path to no file. The rule cannot tell a commit from any other hex token, so it does not
try — **in this repository, a backticked hex token of that shape is a commit id**, and a date, a mask
or a hash fragment written that way is a violation by the writer, not a false positive of the
checker. `CONTRIBUTING.md` states it beside the path rule. A full 64-character sha256 is out of scope
by length, which is why the manifest's hashes do not trip it; an id written with an ellipsis is out
because the ellipsis breaks the token. Cost is at most three `git` invocations per run — a shallow
probe, one `rev-list HEAD`, one `cat-file --batch-check` for whatever that list does not resolve —
not two per reference, and the count of calls is printed beside the count of references. A shallow
clone, a non-checkout, or a machine without `git` prints `sha-lint: skipped (…)` rather than a zero,
the same rule as the `--ids-only` line. Three instances in this entry share one shape: a guard that
passes without ruling on what it claims to rule on. The first was the original `grep -q 'fetch-depth: 0'`
gate, which matched the string in a comment or in another job and is tightened here to a count bound to
every checkout step. The other two are silent failures in this branch, caught in review and fixed here:
a failed `rev-list HEAD` was read as an empty history, and a `cat-file --batch-check` that dropped a row
was read as zero missing — both would have printed a clean count while ruling on nothing. The branch now
checks both return codes, and on failure prints `skipped` instead of a zero.

The locator this tool itself prints, `path:line`, is inside the path rule — the existence check runs
on the segment before the colon — so the format the checker recommends is a format it checks. A
command line containing a path is still out of it.

**Full history is a gate, not a claim.** A shallow clone makes the commit branch print `skipped` and
check nothing, so the workflow's `fetch-depth: 0` is a dependency of this check, not a detail of the
runner's mood. It was already there — it exists because `acceptance_delta.py` measures against the
previous release tag, and a depth-1 clone has no tags — and §0 of `RELEASE.md` now greps
`.github/workflows/validate.yml` for it, because a check that depends on a setting nobody tests is the
defect this entry is about, one file over.

**A commit cannot cite itself.** Reachability is read against the `HEAD` that exists when the gate
runs, which is the commit *before* the one being written. A measurement is therefore pinned to an
existing commit, and this commit's own id is recorded by the next entry — the same ordering rule as a
tag that does not name its own DOI.

**The orphaned `## Unreleased` heading is folded into 0.11.0.** A section titled `Unreleased — a check
that cannot run is not a check that passed` sat between 0.10.2 and 0.10.1 for two releases, and its
change did ship — in 0.11.0, whose entry never named it. It now sits at the end of that entry, with
the archive fact written down rather than the intention.

**`RELEASE.md` gains the action its guard guards.** The gate is now `test "$(grep -c '^## Unreleased'
CHANGELOG.md)" -eq 0`, and §1 says what happens before it: rename the section to `## <version>,
<date> — …` and move it into date order. A guard without that step would fail the next release for
the right reason and no remedy; a step without the guard depends on someone remembering, which is how
the orphan happened.

**`CONTRIBUTING.md` states the path rule for the next person.** A path that resolves to no file
fails, and there is no allowlist: "planned" cannot exempt a path, it can only become prose, and the
reference and its target land in the same commit — the same discipline as a claim and its
re-signature.

**1.0.1 (`10.5281/zenodo.25683788`) deposited `readings/phail-rung-b-clause-defect.md` with three
mislabelled exhibits** (archived sha256 `846787dbf2b8…3bcfe4`; corrected in this tree). Enumerated
from the diff:

1. `Ran:` named `tools/probe_rung_b.py` alone, while `Observed`'s second sentence — `ESS > N` on 13 of
   13 policies — is the output of `tools/phail_audit.py`. The exhibit did not reproduce a sentence it
   claimed, and that sentence was our arithmetic on a real release rather than the validator's finding.
2. The `out-of-ladder` `R-SCHEMA` rejection stood in §4, the evidence position for §3's input
   condition. It is evidence for the *declaration-slot* decision left open in §5 — a third gap, not
   this one — and citing it under §3 attributed to the enum what only the formula shows.
3. The probe did not carry the fact that closes the condition — that no code path derives an effective
   size from a published standard error — so "the input condition has no implementation to be wrong"
   was an inference from a narrative, not a checked claim. It is now a fifth assertion, and it asserts
   the conjunction: the schema refuses the field (B2) *and* the source never reads the name. Neither
   half holds alone — a name can be spelled `se` or built as a key, and a closed schema says nothing
   about the rules that run.

Corrected here: three commands in `Ran:` (the third, `grep -c`, exits 1 on no match and carries
`|| true` so the block is copy-paste-safe), a table labelling each claim by level and stating what it
does not prove, the rejection moved out of §3's evidence and pointing at §5, and the fifth assertion
in `tools/probe_rung_b.py`, wired into CI. The reading itself now opens with the one-line note.

- **1.0.2** deposited on 2026-12-29: version DOI `10.5281/zenodo.25732434`, concept `10.5281/zenodo.24982254`, archive `EEO-ERS-1.0.2-codeload.tar.gz` sha256 `b5ce993096440b6dadf9b8eec51b3f42f1969315b7283a078008193d5aedc4d3`.

## 1.0.1, 2026-12-26 — six attacks answered in prose, and rung B measured

**Class: patch, and the measurement is the evidence rather than the sentence.** No clause gains a
field, no threshold moves, no acceptance set narrows. Against 1.0.0:

```
$ python3 tools/acceptance_delta.py --all --base-rev v1.0.0
ok    closure-delta    0 closed, 0 reopened, 0 added, 0 removed
ok    structure        0 closure hunk(s), 0 field hunk(s), validator unchanged
ok    probes           0 probe(s)
ok    field-witnesses  0 witness(es) for this delta, 1 already spent at the base
ok    replay           30 case(s), 0 drifted
```

Zero hunks on the verification surface, zero probes, zero drifted cases: the acceptance set of
1.0.1 is the acceptance set of the deposited 1.0.0 — **0 rows, 0 flips**, and that is the release's
whole claim, so it is measured against the release and not against a commit near it. The base is
`v1.0.0` = `829b2c5`, the object Zenodo deposited as `10.5281/zenodo.25611959`; the deposit commit
`9455fe9` sits between that tag and this tree and touches bookkeeping only (registry row, CHANGELOG
record, CITATION identifier, the default `--base-rev` in two tools), so the delta spans it without a
clause entering. What changed is what a reader is told a verification state means, and one finding
about a rung.

**ERS-3, ERS-6, ERS-7, ERS-11, ERS-12, ERS-13 — what a state does not carry.** Each clause now prints
the limit of its own label, in the place a reader of the clause will find it. `attested` does not carry
the direction of the preregistration date (#8). `vacuous` does not carry that the clause is
inapplicable, only that its trigger is absent (#7). `verified` on ERS-11 does not carry that `κ` was
computed, nor that the data precondition holds; it carries that `κ` was recomputed from the reference
artifact where those bytes exist (#9). `verified` on ERS-12 does not carry that the planner was
observable: for a closed API the object to recompute does not exist, and the absence is not a finding
about cost (#11). `declared` on ERS-13 does not carry that the seeds could have been sampled: for a
frozen checkpoint seed dispersion is unavailable in principle, not withheld (#10).

Two of the six arrived after the first draft of this entry, and #10/#11 are the same class as #9 —
a precondition failing into the same compliance signal — which is why they are answered here rather
than in a fifth release. The five fields those paragraphs point at — `registration_timing`, an
explicit negative declaration, `kappa_status`, `seed_status`, `instrumentation` — are one decision and
one minor version, not six patch releases.

**CONTRIBUTING.md — the closure rule, answered.** Q1 (the fifteen closed objects and the criterion),
Q2 (no extension mechanism today; `extensions` remains undecided), Q3 (the validator names the object
and the key, and the two `R-SCHEMA` messages are different sentences), Q4 (adding a field is a
versioned act) (#3). The closure itself is unchanged, and `spec/closure-impact.md` still generates the
list.

**Rung B — declared, unreachable, and unguarded.** `tools/probe_rung_b.py` builds a report at Rung B
with the three inputs `spec/rungs.md` §3 names and no cluster table. It is REJECTED by
`ERS-2 R-2.3`, and the number Rung B exists to produce — `n_eff` — is never computed; adding the
standard error the rung is built on fails `R-SCHEMA` because `correlation.se_clust` has no field. Two
obstructions, five deposited versions, no report in the tree ever claiming the level. Separately, the
input condition admits a posterior interval: applied to PhAIL's published intervals the formula returns
`ESS > N` on 13 of 13 policies, which `deff >= 1` makes impossible. Filed as
`ATTACK: clause spec/rungs.md §3` — editor-authored, `readings/phail-rung-b-clause-defect.md`, exhibit
`python3 tools/probe_rung_b.py --check` in CI.

**Two new pages, both generated.** `readings/phail-rung-b-audit.md` (the thirteen rows and the
diagnosis) and `readings/phail-multistep-slice.md` (the only published count table, bounded and
compared), from one transcription in `readings/data/phail-table3-2026-12-10.json`; the CSVs beside it
are the script's output. `readings/attack-responses-2026-12-26.md` holds the six dispositions as
postable text, with the standing paragraph corrected: #3, #8, #9, #10 and #11 are external, #7 is
editor-authored and does not count toward §0.9(b).

**One gate narrowed, and the narrowing is paid for in the same commit.** `tests/run_status.sh` check 12
compared `election.governs` to `VERSION` exactly, so a patch inside a signed series failed a test
written for a status transition. It now compares major.minor — and that weaker claim is carried by
three things rather than asserted:

- **ERS-0 §0.9** now says the scope of an election is the series it names, major.minor, not the byte
  version, and that a signature naming another series is refused.
- **`tools/gen_status.py`** refuses a signature whose `governs` names a different series, in either
  direction, with a message that names the series.
- **`tests/run_status.sh` 12b** is the two refusals, executed: `governs: 0.11.0-draft` and
  `governs: 1.1.0` each fail to render. `STATUS.md` prints the scope beside the signature, so the
  page and the rule say the same sentence. `tests/run_status.sh` now prints the fifteen names under
  its own count — `1` through `14`, with `12b` between `12` and `13` — so the integer is checked
  against a list rather than against prose, and a patch that adds a check lengthens the list.

**Defect D7 — Rung B is declared, unreachable, and its input has no field.** The ledger's seventh item
and the first one that shipped in every deposited version, so the numbering rule applies: it existed
in a tagged, deposited artifact (0.9.1 through 1.0.0), and it is not an erratum found before a tag.
Three mechanisms, one repair, and they are separable because they fail in different places:

| # | target | mechanism | repair |
|---|---|---|---|
| 1 | `tools/validate.py` `R-2.3` | demands a cluster table at every rung above the floor, without reading `rung.claimed`, so Rung A-'s artifact is required at B | branch on the rung |
| 2 | `schema` `correlation` | closed, and carries `se_basis` but no `se_clust`; Rung B's only added input cannot be written down | add the field (minor) |
| 3 | `spec/rungs.md` §3 | declares an input the schema cannot hold, and requires no check on what the number means | align with 1 and 2, add the four input conditions |

The first is measurable today: `python3 tools/probe_rung_b.py` builds a report at Rung B with the
three inputs §3 names and no cluster table, and it is REJECTED with no rule ever printing `n_eff`.
The second is measurable in the same command: the same report plus `correlation.se_clust` fails
`R-SCHEMA` with `'se_clust' was unexpected`. The third is the input condition Findings B records —
`ESS > N` on 13 of 13 PhAIL policies, our arithmetic and not the validator's, since the validator
computes no `ESS` at all.

Why it survived five deposits: no report in this tree ever claimed the level. Thirty golden fixtures
and two worked examples, none at B; the level has been in the spec since the draft series and has
never been executed. That is "a check nobody can observe" one level up — not a rule that never fires,
but a whole rung no report can enter.

The fix is one minor version with a `claimed: "B"` golden fixture that must reach ACCEPTED, because a
rung repaired without an example is a rung still never walked. It lands with the five status fields,
the `extensions` mechanism and the model-based-release question, in one 1.1.0.

**The README's tense, which no metadata check reads.** `tools/meta_check.py` compares version
fields: `VERSION`, `.zenodo.json`, `CITATION.cff` and the README status line's version. It cannot read
the sentence around them, so a release whose README still said "deposit pending" after a deposit — or
still named the previous release after a bump whose anchor had drifted — would be green in all five
places and wrong to a reader. `tools/bump_version.py` is the bump, and every edit it makes is an
asserted anchor followed by one replacement: a drifted anchor stops the run, names the file and the
anchor, and writes nothing. It also refuses to repoint `.zenodo.json`'s `isIdenticalTo` at a tag other
than the previous release's, and leaves the DOI row alone, because minting one is a deposit and not a
string.

**`RELEASE.md` said the default base was `v0.10.2-draft`.** The deposit commit moved the
default `--base-rev` in `tools/acceptance_delta.py` to `v1.0.0` and left the page that tells a
releaser which command to run describing the old default, so the gate and its instructions
disagreed about which release a patch is measured against — the same shape as a status line that
names the previous release, one file over. The page now names `v1.0.0`, and its checklist line runs
the command with that base.

**`spec/closure-impact.md` is one release's record, and the checklist rewrote it.** The gate in
`RELEASE.md` ran `acceptance_delta.py --all --write-doc` at every release, but that document is the
closure list of the version that changed the acceptance set — README and the 0.11.0 entry both cite
it for the fifteen objects 0.11.0 closed. Run against `v1.0.0` it replaces those fifteen rows with
"0 rows", which is true about 1.0.1 and false about the doc it overwrites. A patch now measures and
does not write: the fifteen rows stay, and this release's zero is the console output and the block
above.

**The deposit record described the previous release.** `.zenodo.json` is copied into the Zenodo
deposit verbatim, and the tagged 1.0.1 tree still ended its description at "1.0.0 changes no clause",
carried `notes: Released 1.0.0`, and dated `CITATION.cff` `2026-12-25` — so the record a reader would
cite for 1.0.1 would have described 1.0.0. `meta_check` reads version fields and none of these three,
which is the README-tense failure one file over, and this time inside the tag the deposit is made
from. The fields now name 1.0.1; `tools/bump_version.py` asserts all three (the date against the one
the README carries, the release string in `notes`, and a refusal to ship a description that never
names the version), and the entry saying "the release this file describes" now moves to the past
tense only when `registry.md` holds a deposit row for that version — the entry asserts a deposit, so
the registry is what decides it.

**Not in this release, and deliberately.** No `extensions` namespace (#3), no negative declarations
(#7), no `registration_timing`, `kappa_status`, `seed_status` or `instrumentation` (#8, #9, #10, #11),
no change to §3's input condition pending the same decision, and no `claimed: "B"` fixture — the
fixture belongs with the repair, since a fixture that documents an unreachable level would freeze the
defect as expected behaviour. Each of those is 1.1.0, with a probe per rule and one acceptance delta
covering all of them.

---

- **1.0.1** deposited on 2026-12-27: version DOI `10.5281/zenodo.25683788`, concept `10.5281/zenodo.24982254`, archive `EEO-ERS-1.0.1-codeload.tar.gz` sha256 `ff21af18d44ddb5d7f4ad21edff122b348d2d22cb3cfd4f42b364c9821b91917`.

## 1.0.0, 2026-12-25 — the status transition

**Class: major.** ERS-0 §0.8 reserves major for 1.0 and for retiring a clause, so the number
decides the class here and the measured delta is reported rather than used to derive it. The
exception is now written down in both places a reader would apply the test — `spec/ERS.md`
("Version numbers") and the class list of `spec/terms.md` — because §0.8 taken literally, against a
delta that measures empty, would make 1.0.0 a patch.

The measurement, at the base the class question is about:

```
$ python3 tools/acceptance_delta.py --all --base-rev v0.11.0-draft
ok    closure-delta    0 closed, 0 reopened, 0 added, 0 removed
ok    structure        0 closure hunk(s), 0 field hunk(s), validator CHANGED
ok    probes           0 probe(s)
ok    replay           30 case(s), 0 drifted
ok    field-witnesses  0 witness(es) for this delta, 1 already spent at the base
```

Empty on the acceptance set, and honest about the one surface that did move: `tools/validate.py`
differs from the tag by 0023's vacuous-layer hunk, which landed after `v0.11.0-draft`. `params`
confirms that no tolerance left the table and entered code, and the single field witness
(`triple.attribution = whole-system`) is the one 0.11.0 already spent — reported as spent at the
base, not counted as this release's.

Against the default base (`v0.10.2-draft`) the same command prints the sixteen rows 0.11.0
declared: fifteen closures and one field, the same objects, the same probes, the same witnesses.
Those rows lie between 0.10.2 and 0.11.0; 1.0.0 adds none and withdraws none.

Two readings that this base exposed were fixed rather than tolerated, and the fix ships here.
`check_params` demanded that every table entry replace a literal in the validator — a question
about parameters *this* delta introduced; against a base that already names them it printed six
fixed complaints ("replaced nothing — a parameter the validator never had"), and it now skips ids
the base already carries. `check_field_witnesses` counted a witness whose base already rejected the
value, crediting this release with an earlier one's work; such a row is now reported as spent at
the base and only `ACCEPTED -> REJECTED` counts. Both had been printing a verdict the tree did not
support, which is the failure mode this file keeps returning to.

The rationale paper summarizes `0.11.0-draft` (DOI `10.5281/zenodo.25541158`). Because no clause
changed in this version, that summary applies unchanged and the paper is not re-issued to cite
1.0.0: the version a result cites is the version it followed (ERS-10), and the two-way binding —
the standard naming the paper as its rationale, the paper naming the standard's concept DOI — is
recorded in deposit metadata, not by editing either artifact.

The `0.11.0-draft` section below is frozen — its tag is pushed and its deposit is minted, and a
record of a release is not edited after the release.

**Status.** `draft` was answering two questions at once: whether the series may be called 1.0
(eligibility), and whether anyone has said so (election). **ERS-0 §0.9** now separates them and
fixes how each is recorded. Eligibility is derived from `status.json`: §0.9(a) an adoption by an
organisation that is not the publisher, in `registry.md`, with evidence; §0.9(b) a public review
by someone who is not an editor that has been **dispositioned** — an accepted defect carried
into a release with a probe and a witness, or an argued refusal that names the argument. A reply
that only acknowledges is not a disposition, and a review without one is not a claim.
Externality is an account fact, not an assertion: an outside review carries GitHub's
`author_association` of `NONE`, read from the API on a stated date, and an editor cannot attest
externality. `NONE` is necessary and not sufficient — it records no commit, pull-request,
collaborator or membership link at the time of reading, and it is computed on read, so a
reviewer who later contributes would stop showing it; the claim records the date and the
endpoint, and `RELEASE.md` §0 re-reads it before a tag. The editors list is part of the same
stack and is kept accurate: this version's list named an account that does not maintain this
repository, and now names the organisation and its two current maintainers.
`tools/gen_status.py` validates the claims, renders `STATUS.md`, and CI regenerates and compares
it. Election is a sentence with a signer, a date and a version; eligibility is a precondition,
not a decision, so an eligible draft states the condition it waits for and a review date, and
1.0 without eligibility is refused.

Two facts changed the page in review, and one of them changed it in the direction this file is
usually written about. **§0.9(b) was met on 2026-12-22 and the ledger did not say so.** Two public
reviews by an outside account met every condition of the branch while `status.json` carried no review
rows at all: issue #1, on ERS-12's three unreachable declared items, answered once on the day it was
opened (23:04Z) with an addendum the next morning, dispositioned into the 0.10.1 erratum; and issue
#2, on ERS-13's thresholds, whose answer exposed the operation count and the interval family and was
dispositioned into 0.10.2. Both accounts read `author_association: NONE` on 2026-12-24. The first render of this page therefore said "no
outside review has been answered yet", which the public record contradicts: a D3-class failure, prose
asserted against the repository's own evidence, caught before publication and recorded here because
the ledger that hides a discounted self claim can also omit an earned one. The status line is now
what the claims support: `eligible via B on 2026-12-22; elect draft until the technical report is
posted (review by 2027-01-31)`. The disposition's date is the day its evidence shipped — the deposit
date — not the day someone agreed in a comment, and the branch is dated by the earliest qualifying
disposition, so a later review cannot postpone when the criterion was met. The election is signed by
the organisation, governs `0.11.0-draft`, and is re-signed when its condition is met or at the review
date, whichever comes first; a met condition cannot be reused as a reason to stay draft, because 1.0
is the default at that point. The generator now refuses a signed sentence whose waiting condition has
since appeared on the record: the signature would be stale, and the failure this entry describes
becomes a class the tool catches rather than a class the editor remembers. The archive's partial
adoption stays on the page as a `self` claim, marked as a founding sibling instrument: its releases
are the publisher's own wherever they are hosted.

`tests/run_status.sh` holds ten rules, five of them refusals: a self claim marked external, an editor
attesting externality, an outside review without `author_association: NONE`, a review without a
disposition, and an election whose waiting condition is already on the record. The two state
sentences are held apart too — an ineligible series prints `draft, by ineligibility`, never `elect
draft` — and B is dated by its earliest disposition rather than its latest.

No defect number is filed for the near-miss above. A `D` number attaches to a defect that entered a
tagged or deposited artefact; this one was caught on the working tree, before publication, by an
internal reader, and never reached a DOI. Recording it here and adding the check that makes the class
unrepresentable is the treatment; numbering it would put an unpublished draft into a ledger whose
numbers mean "this shipped".

**Vacuous.** The verdict layer could not tell "the clause was met" from "the clause had nothing to
check", and it could not tell either from "the clause was never looked at". Three labels now do:

- a conditional clause whose trigger is absent prints `vacuous` and is counted apart from `passed` —
  at Rung C that is **all five** of them (ERS-6, ERS-7, ERS-11, ERS-12, ERS-13), which is the count
  `spec/matrix.md` already generates ("5 are conditional (ERS-6, ERS-7, ERS-11, ERS-12, ERS-13)").
  Before this entry three of the five returned without printing a row at all, so a report could not
  tell a reader which clauses it had skipped; the two that did print were the two this file had
  already labelled "the clause most likely to be argued with in review";
- a clause that only spoke when it failed now speaks when it passes: ERS-10 prints `R-10.0` instead
  of printing nothing, because silence and absence are the same thing in an output;
- the summary counts them separately, and only when there are any:
  `6 passed, 0 attested, 0 warnings, 13 not satisfied, 5 vacuous` for a fresh skeleton.

The verdict is unchanged — the standard does treat an absent claim as satisfying a conditional
clause (Known limitations) — so this is a presentation change with a doctrinal point: the failure
mode this standard attributes to templates is a blank section that reads as complete, and a
validator whose own output does that is making the same move it rejects. The three verification
states are untouched; `vacuous` is not a fourth state, it is the label for a clause that never
entered one.

**Write.** The validator was never the barrier to a third-party implementation; the first
`report.json` was, and the answer until now was a file to copy. `tools/init_report.py` writes the
skeleton from the only two numbers Rung C is built on — `k` and `N`, one row per cell — and refuses
everything else: no hash, no date, no plausible number, and no default for a release's identity,
because a skeleton that named itself would be the defect this file keeps writing about. `--check`
prints what is still empty with the clause, the rule and the field, and it prints the clauses the
file leaves *vacuous* rather than letting them pass as satisfied: at Rung C that is all five
conditional clauses, ERS-6 (no significance claimed), ERS-7 (no annotation reported), ERS-11 (no
judges), ERS-12 (no planner), ERS-13 (no seed dispersion). `tests/run_init.sh` holds these properties: a
fresh skeleton is REJECTED rather than ACCEPTED; it carries no 64-hex string and the only 40-hex
value in it is the commit the caller supplied; every emitted key is one the accepted example already
carries; and the rules `--check` prints are exactly the rules the validator fires. The last one is what makes
that list a checklist rather than a wish: with the values an author already has, the same tool
reaches the example's verdict, 8 passed and 4 attested. How many checks the script runs is printed
by the script, not typed here.

Neither finding is a defect, and neither is filed as one. The first is the declared/attested
boundary this file already states — the validator checks the shape of an attestation, never its
truth — so a free-text field that reads `TODO` is not something a validator can catch without a
blacklist that would grow forever; the tool's answer is the one the boundary implies, an empty value
that a rule must fire for. The second is a limitation written down before the tool existed: "the
matrix treats 'conditional' cells as satisfied when the corresponding claim is absent … This is
intentional, and it is the clause most likely to be argued with in review." What the tool added is
that the argument now has an exhibit a reader can run: the skeleton completed with exactly the fields
`--check` lists, and nothing about `claims_tests`, `type1` or `annotation`, is ACCEPTED — `8 passed, 2
attested, 0 warnings, 0 not satisfied, 5 vacuous` — so a conforming release can stand with all five
conditional clauses never entered. The fresh skeleton itself is REJECTED; that is the first
assertion in `tests/run_init.sh`, and the completed one is its last.

`validate.py --table` prints that tally — rows per clause, and the totals it adds up to — from the
findings themselves, so a document that quotes the numbers does not type them; `tests/run_init.sh`
holds the table to the summary line, and holds both to the findings. The two counts agree on the
verdict and not on the arithmetic: the completed skeleton is `8 passed, 2 attested, 5 vacuous` and
the packaged example is `8 passed, 4 attested, 3 vacuous`, because the example declares
`claims_tests` and `annotation` and so has two clauses checked that the exhibit leaves vacuous.

The same commit answers the question the write side raised instead of asserting it.
`tools/whatif_triggers.py` prints, for any report or for every report this repository can read, the
verdict today and which of `claims_tests` / `annotation` are absent — that is, which releases would
stop passing if omission stopped satisfying the clause. Measured here: 6 of 32 reports are `ACCEPTED`
in this tree and 0 would flip, because one generator produced all 32. The empty set is a fact about
the corpus, not about the field, and the tool is published so a releaser can price their own.

**Tool.** `tools/record_deposit.py` wrote `tag archive` into every row it created — a label it had
no way to check. The file it hashes is the file the editor uploaded, and for `0.11.0-draft` that
file is a content-identical rebuild (`git archive | gzip -n`), not the codeload archive. The row
now says `deposit archive` and carries the size, and `--tag-archive` makes the other relation a
measurement: `byte-identical` only when the two sha256 agree, `content-identical — N files, same
per-file sha256` only when the manifest check passes on both, and no note at all otherwise. The
`0.11.0-draft` row was written by the old label and corrected in the deposit commit before it was
pushed; the tool's default was the defect, not the row.

**Check.** `tools/meta_check.py` rule 4 refused any version DOI named for the current version —
"which cannot exist at the tag" — by looking for the words "to be minted". Whether it exists is a
fact about `registry.md`, not about the clock: the rule now requires the row, and requires the
recorded value. The tag-time case falls out unchanged (no row, so the description must say "to be
minted"), and the post-tag bookkeeping commit stops needing an exemption.

**Order.** `gen_manifest.py` has always hashed the index blob — the right bytes to hash — but it
wrote the manifest whatever the tree looked like, so `gen_manifest.py` then `git add -A` shipped a
manifest describing the tree as it was before the `add`, and `git add -A && gen_manifest.py &&
git commit` shipped the previous one, which is how `0.11.0-draft`'s two process commits went out
with a manifest that disagreed with `RELEASE.md`. Written down is not enforced: the tool now
refuses a tree that differs from the index, stages `MANIFEST.json` when it writes it, and
`--record` stages the three files it has just rewritten — `registry.md`, `CHANGELOG.md`,
`COUNTS.json` — before it asks for a manifest. `--self-test` no longer reports an uncommitted tree
as a rejected archive: a check that cannot run says so, and exits 2.

**Entry.** The validator was never the barrier to a third-party implementation; the first
`report.json` was. `README.md` told a reader to run the validator on "your report", and the
repository carried no report to copy: the golden cases are generated, 3 240 lines at Rung A, and
named after the defect each one provokes. `examples/` now holds one accepted Rung C report, one copy
broken in a single field (`correlation.floor_interval` set to `[N, N]` where the rung requires
`[k, N]`, the "k is a ceiling" reading `spec/rungs.md` §4 forbids), and the commands that show
ACCEPTED, REJECTED with its blocking clause, and the exit codes. The numbers are the golden
fixture's and the file says so; the shape is what a real release fills in. CI runs both and fails if
the broken copy starts passing.

**Fetch.** `RELEASE.md` §0 gains one item about the release page: the release must give a code URL
and a data URL that resolve. Half of it is mechanical, and the entry now says which half — `curl -sIL`
must return 200 for both, and the code URL's archive hash must equal the deposit row's sha256, which
`record_deposit.py --tag-archive` already compares. The other half is not: a URL resolves for a
reader who is logged in and is dead for everyone else, so both are opened in a private window before
the tag. The item comes from a 2026 case rather than from taste — a September 2026 audit of seven VLA
benchmarks (arXiv:2609.37771) announces that it releases bug fixes and revised settings and carries
no repository address, so its artifacts cannot be fetched, only believed. The same commit corrects
the `RELEASE.md` copy of the CI paragraph, which still carried the "two commits edited in the browser"
sentence `CHANGELOG.md` had already replaced: one wrong sentence sitting in two files is two places
to fix, and the two now read alike.

**Reader.** A standard that only checks reports cannot say anything about a leaderboard whose `k`
and `N` are not printed, and 2026 is not an empty field. `examples/reading-public-numbers.md` names
the neighbours and dates the comparison: the VLA benchmark audit (arXiv:2609.37771 — 22 bugs and 4
design limitations over seven benchmarks, a baseline going from 0.4 % to 53.2 % on LIBERO-PRO Spatial
once they are fixed) and the cluster forming around it (arXiv:2611.22291); the HAL and τ²-bench audit
from published artifacts alone (arXiv:2611.04399, whose maintainers confirmed three findings within
five weeks); the coding-board audit that prices a certifiable harness comparison at 28 and 20 runs
(arXiv:2612.00693) and the selection-cost theory under it (arXiv:2612.36344); the SWE-Bench Pro
release that revised 102 of 731 tasks and moved one model 19.29 points and another 0.05
(arXiv:2609.08149); and five reporting templates (EvalCards, Evaluation Cards, Audit Cards, Eval
Factsheets, BenchmarkCards). As of 2026-12-24 none of them returns a verdict on a submitted report —
a dated, finite, refutable claim, and the only one this page makes. It also records two corrections
it made in public: the leaderboard figures that circulated first were one arm with the gap rounded
(679 for a 5.16-point gap, where one arm unrounded gives 638 and the two-arm convention 1 275), and
the script checks that table's arithmetic rather than the fidelity of its transcription. Consistency
is not validity; a page about over-claiming does not get an exemption.

**CI.** The workflow has been green for most of this series. Its earlier reds sit on the `0.10.0-draft`
and `0.10.1-draft` deposit commits and on two commits whose titles are metadata edits (`Update
release date and DOI in CITATION.cff`, `Revise draft status and DOI details in README`). The logs
for those two runs no longer return a failed step, so the titles are all that can be cited, and
none of the reds is the reason below. From the 0.11.0 acceptance set it went red on every push for
a reason its own log states — `cannot read schema at v0.10.2-draft`: `checkout@v4` clones one
commit, `acceptance_delta.py` measures against the previous release tag, and a clone without tags
made that step die before any other check ran. Seven pushes. `fetch-depth: 0` fixes the clone; the
green run is now a pre-tag item in `RELEASE.md` §0, because the failure mode was an unread check
rather than a broken one.

**The wait ended on 2026-12-25.** This series' election waited for "the technical report is posted
where a reader can cite it". The report is posted — *From Trial Counts to Evidence*, DOI
`10.5281/zenodo.25606951` — the claim `delivery-rationale-doi` records it at a link a reader can
open, and the same commit re-signs the election to 1.0: eligibility on branch B on 2026-12-22, the
named condition on 2026-12-25. With both on the record, staying draft would need a new reason, and a
reason that has been answered cannot be reused. `tools/gen_status.py` refuses to render the old
sentence from the moment that claim exists, so the re-signature is not a promise kept by hand.

The sentence now names what met the condition, rather than leaving a reader to join the signature
to the claim table: `elect 1.0, delivery-rationale-doi met on 2026-12-25, signed by Embodied
Evaluation Observatory on 2026-12-25`. A bare `elect 1.0` reads as a decision still being taken.
`tools/gen_status.py` refuses a 1.0 that names no claim, names one not on the record, or stands on
a claim dated after the signature that cites it; the page's own gloss of *election* says an
author, and says that the author may be the organisation — the signature is institutional and the
prose now matches it. `tests/run_status.sh` carries fourteen checks.

- **1.0.0** deposited on 2026-12-25: version DOI `10.5281/zenodo.25611959`, concept `10.5281/zenodo.24982254`, archive `EEO-ERS-1.0.0.tar.gz` sha256 `a8f8ccfa115acafe19e0cb375e05fe346ae648744cefd2514b9a3d33708fbf1b`.

## 0.11.0-draft, 2026-12-22 — minor version: closure as a rule, and the rule that decides what a version is

**Class: minor.** The acceptance set changes. Sixteen rows: fifteen objects that a report could
carry unnamed keys in are closed, and one field's admitted values are tightened. A report that
passes at `0.10.2-draft` and writes an extra key in any of the fifteen fails here; a report that
writes `attribution: "whole-system"` fails here too, and that second row is not a closure and no
closure map could see it. The list is generated from the schema pair — `spec/closure-impact.md`,
one row per pointer — and each row carries a witness: a probe accepted by the `0.10.2` validator
and rejected by this one at the path the row names, or, for the field row, a value the old
validator accepted and this one rejects.

**The proof is structural; the replays are evidence.** The verification surface — the schema with
its annotations stripped, plus the validator's hash — differs from `0.10.2-draft` in exactly
sixteen hunks, and each of the sixteen maps to a row. That is a statement about a finite object,
and it is decidable. The corpus replay (30 of 30, same verdicts, same clauses, same rule IDs) and
the probes are measurements on a sample; they are what makes the structural statement believable
and they are not what establishes it. The distinction is not decoration: closure alone turns out
to cost nothing today — no fixture changes verdict — while the field row does cost something,
and a "no fixture moved" argument would have missed it for the same reason it missed D4.

This version also edits `tools/validate.py`, and that edit is not exempt from the paragraph above.
Its whole content is that every tolerance moved out of the code and into `schema/params.json`,
which the validator now reads; the numbers themselves are identical, and the parameter check
compares the numeric constants of the base validator with this one so that "the numbers are
identical" is a result rather than a claim. A tolerance whose value moved would fail there — the
schema diff cannot see the code, and a replay on thirty fixtures cannot see a tolerance either,
which is exactly the reading of a corpus that D4 already cost this project once.

One number in this paragraph needs care so a reader does not misread it: while this work was in
progress the corpus failed 29 of 30, because closing `triple` exposed the field the schema never
declared (D4). That was an unpublished intermediate tree. The version published here fails
nothing that `0.10.2-draft` accepted, except reports carrying a key in one of the sixteen rows.

Six defects and one erratum are recorded, which is more than the two the replies first
counted. The count is not a formality: `ERS-10`'s second gate is substantive public review, and
a defect ledger that understates itself is a gate that opens early. Attribution is per item.

1. **No extension policy, and closure with no criterion (defect D1, reported — issue #3).** The
   schema closed seventeen objects and left eighteen open with nothing but the attention paid at
   the time: `cells[]` closed, `correlation` open; `judges[]` closed, `type1[]` open; the root
   closed, its own `report` child open. The prose never said the schema was closed at all, so a
   reporter could not tell a declarable key from an undeclarable one, and the two-edit problem
   behind issue #1 had a second door. **ERS-0 §0.7** now states the rule — an object that
   enumerates its fields is closed, an object whose contents are named by the artifact it points
   at is a namespace and stays open (three: `annotation`, `attestations[]`, `clusters[]`) — and
   `tools/gen_closure.py` refuses to emit a map in which an enumerated object is open.
   `schema/closure.json` is that map, keyed by JSON Pointer, so `scripts[]`'s object branch is
   `/properties/artifacts/properties/headline_recompute/properties/scripts/items/oneOf/1` and not
   the ambiguous `scripts[1]`. The map's census is a rule too, because a census that is not a rule
   cannot be audited: a data object declares `properties`, has an instance path, and is not inside a
   conditional branch; everything else that declares `properties` is a non-data node counted apart.
   It reads thirty-five data objects — thirty-two closed, three open with their reasons written
   down — and two non-data nodes, `planner`'s `if.not` and `then`. §0.7 also records the trap those
   two expose: a parent's `additionalProperties: false` cannot see a property declared in its own
   `then` branch, so a field can be declared where the closed parent forbids it and nothing fails.

2. **The schema never declared a field ERS-1 requires (defect D4, found by the check built in
   this item).** `triple.attribution` is in ERS-1's field list, in `schema/clauses.json`, and in
   the validator (`R-1.4`), and it was **not in the schema**. While `triple` was open the key was
   accepted by accident, so nothing failed and nobody noticed; closing `triple` would have made
   a field the clause demands impossible to declare — issue #1's failure mode, rebuilt by the
   repair for issue #3. It is declared here, with the `composite` / `component:<id>` pattern.
   The mechanism that found it is now permanent: check 1 of `tools/acceptance_delta.py` resolves
   every field in `schema/clauses.json` against the schema, and on the `0.10.2` tree it reports
   exactly this one. Two things about this defect are worth more than the fix. It is **old**: ERS-1
   has required `attribution` since 0.9, so the field was undeclared for two releases, and what
   kept it invisible was openness itself — the key passed as an anonymous member of an object that
   admitted anything, so no validator had an opinion and no fixture could dissent. And the fix is
   itself an acceptance change that the closure map cannot see: declaring the field with the
   `composite` / `component:<id>` pattern rejects values the old validator passed, which is row 16
   of the impact list, witnessed by `"whole-system"`. A malformed value now fails `R-SCHEMA`
   before `R-1.4` — same verdict, different rule ID — and ERS-1 states that precedence, because a
   reader diffing rule IDs between versions would otherwise see a change that is not one.

3. **ERS-2 did not say the thing ERS-13 said it said (defect D2, found while answering — issue
   #5, not raised by it).** ERS-13 called its own bounds †"the same kind of statement ERS-2 makes
   when it calls `deff` exact for a mean and not for a distributional distance". ERS-2 contained
   no such statement, and the sentence was two days old: added by `0.10.2` itself, in
   `spec/ERS.md` and in the entry above, never checked against the clause it cites. ERS-2 now
   says it — `deff` is the variance ratio for a mean or a proportion, not the design effect of a
   KS statistic or any other distributional distance, and `n_eff` is not the size of one cluster
   — and it also says what passing the clause does not mean: the arithmetic is checked, the
   design is not, and a cluster distribution with one cluster holding most of the trials passes.
   ERS-10 gains the drafting rule that would have prevented the reference: a statement about
   what another clause requires is written **in that clause**, not paraphrased from a distance.

4. **ERS-11 printed a number that contradicted its own example (defect D3, reported — issue #6;
   and one erratum).** The width paragraph gave `0.07` at `n = 350` and `0.34` at `n = 30` with
   no method named, and the two figures are not two points of any one expression: under
   `SE(κ) ≈ √[p_o(1 − p_o)/(n(1 − p_e)²)]` the section's own fixture (`p_o = 0.943`,
   `p_e = 0.504`) gives `0.098` and `0.334`. `0.07` is 28.5 % short — a different answer, not a
   looser one — and `0.34` is a last-digit rounding of `0.334` at two places. Both change:
   `0.07 → 0.10`, an editorial defect with a falsified figure in normative prose; `0.34 → 0.33`,
   an erratum of transcription. They are recorded separately because they are different
   failures. The paragraph now prints the expression, `z = 1.96`, the two-decimal half-up rule
   ERS-6 states for `rate`, and the name of the approximation — fixed-margin large-sample normal
   — so the two widths are reproducible from `(p_o, p_e, n)` instead of being asserted. The
   variant is also named: **Cohen's `κ`**, the one variant four counts determine, which the
   validator has always recomputed while the clause said only "`κ` from the two margins".

5. **A tolerance that decided acceptance and was printed nowhere (defect D5, found in review of
   this version; code→clause, same family as D4).** `R-11.7c` compared the printed interval width
   against `upper − lower` within `0.002`, and no clause said so: the number existed only in
   `tools/validate.py`. A report could not know when a two-decimal width was legal, and the only
   prose that described the tolerance described it wrongly — that sentence is corrected where it
   lives (see the note below), not in this file, because it was never clause text. The repair:
   ERS-11 prints the tolerance and the condition under which it is the right comparison — the
   interval and its width at the same precision, since two-decimal rounding moves an endpoint by
   up to `0.005` — and the parameter moves into `schema/params.json`, where the classifier of a
   change can see it. The value is untouched; widening it would move the acceptance set, which is
   a minor version and not a correction. The defect is not editorial: what was missing was an
   acceptance parameter, not a digit.

6. **A real DOI labelled as the wrong version's (defect D6, found by the check added above, before
   the tag).** `CITATION.cff` describes each version DOI under the version it belongs to; the bump
   to 0.11.0 rewrote `0.10.2-draft` to `0.11.0-draft` in that description and left the value alone,
   so the tag would have shipped a file claiming that `10.5281/zenodo.25524946` — the 0.10.2
   deposit — is the version DOI of 0.11.0. It resolves, which is worse than an unresolvable one: a
   reader following it lands on a different tree believing it is this one. `.zenodo.json` carried
   the same class of staleness one level down, describing 0.10.2's content and pointing
   `isIdenticalTo` at 0.10.2's tag — a file naming this version and describing the previous one.
   Both are corrected here; `meta_check.py` is the check that would have caught them, and it fails
   on the base tree's own claim only if that claim is wrong, which it was not. The defect is
   bibliographic, not acceptance: no verdict moved, and no number did.
6. **A version number now means the acceptance set (ERS-0 §0.8, ERS-10).** †"No printed number
   moves" was the promise the last two releases made, and it is not the one that matters: a
   closure moves no number and can still fail a report, so a patch that promises numbers is
   promising the wrong object and can keep its word while breaking it. §0.8 defines the
   acceptance set, makes a patch the class that leaves it unchanged (proved by corpus and probe
   replay), makes a minor version the class that changes it (proved by printing the impact list
   and a witness per row), and requires every release to state its class in this file. Measured
   by `tools/acceptance_delta.py`, not asserted.

7. **`0.10.2-draft` reclassified, one line, tag untouched.** By §0.8 the `0.10.2` release was a
   minor version: ERS-13's bounds moved from the operation count to the effective size and a
   report printing `0.0124` for a 0/240 cell went from accepted to rejected. It was described as
   a normative change and an "erratum" in turns; the tag is immutable, its number stands, and the
   classification is recorded here rather than in the reflog. Precedent is not a rule: 0.10.2 got
   the classification right by argument, which is why the argument is now written down.

**Orphan debt, printed rather than promised.** The reverse coverage check — every declared field
belongs to a clause — was adopted on a tree that already had gaps, and the gaps are real: the
clause field tables enumerate objects and not all their leaves. Nineteen fields at this version,
each an exact path with a reason in `schema/orphans-accepted.json`, each named in the generated
`spec/closure-impact.md`. Nineteen, not the eighty-two a first count reported: that count compared
`judges[].confusion.tp` with `judges.confusion.tp` and called the notation a defect, which is the
same error as a census that counts conditional fragments as objects. Canonicalising both sides
left nineteen, and two of those were fixed on the spot because the clause prose named them and the
table did not (`triple.clock.event`, `degenerate.flagged[]`). The ratchet has teeth in both
directions: a new orphan fails, a stale entry fails, and the list cannot grow without a flag no
workflow passes. The tag condition is a green ratchet and a printed number, not zero.

**Tooling this version adds, all of it in `tools/` and all of it runnable as one command.**
`gen_closure.py` emits the map, applies the policy, and counts by the census rule — data objects
and non-data nodes apart, every open node with its reason. `acceptance_delta.py` checks field
coverage in both directions, the clause prose against the field table (a field a clause names in
words and the table omits is invisible to coverage from the other side), the acceptance parameter
table against both the clause text and the validator's numeric constants, the orphan ratchet, the
closure policy, the closure delta including objects added and removed, the structural delta of the
verification surface with a declared witness required for every field hunk, the probes, the field
witnesses, the corpus replay, and `--history A B`. `schema/params.json` is the one home for every
number that decides acceptance; the validator reads it and contains no tolerance literal, which is
what makes D5's class mechanically impossible rather than a matter of care. `ref_lint.py` resolves every clause, rule and section ID against
this tree and checks every quotation attributed to a clause against clause text other than the
section quoting it, with an explicit `†` mark for a change log quoting text that has been
withdrawn and a ledger for the four spans that are not quotations at all. The quotation check is
the one the earlier draft deleted: it produced fourteen false positives, all from a line wrap
inside the quotation, and the repair was one whitespace normalisation. Deleting it would have
left D2's class with no mechanical check on the day ERS-10 made quoting verbatim a rule.

`meta_check.py` compares the claims the deposit metadata makes about a version number with the
only record of what happened, `registry.md`: the four places the version string appears, the tag
`.zenodo.json` calls `isIdenticalTo`, and every description reading "version DOI of <version>" —
a real DOI cited under the wrong version resolves to a different release and reads as if it were
this one, which is D6 below.

CI runs every one of these on every commit, not only at release — D4 sat in the tree from 0.9 to
0.11 because nobody ran the check that finds it, not because it could not be found — and
`RELEASE.md` runs them again before a tag: a tag cannot be moved, so a check that runs afterwards
is a check that runs too late.

**ERS-11, ERS-2, ERS-10, ERS-1, ERS-0 (§0.7, §0.8), schema, params, tools, CI, RELEASE.md.** No clause
recomputes a different number than it did at `0.10.2`: the corpus replays 30/30 unchanged. What
changed is which keys a report may carry, and which values one field admits.

- **0.11.0-draft** deposited on 2026-12-23: version DOI `10.5281/zenodo.25541158`, concept `10.5281/zenodo.24982254`, archive `EEO-ERS-0.11.0-draft.tar.gz` sha256 `ff038a9715368cd57c78343c677914b4d9da59ce9b129d1bcaa3d844884778f4`.


**A check that cannot run is not a check that passed (folded late).**
**Tooling, ERS-10's schema step. No clause, no rung, no threshold, no fixture's verdict.**
`tools/validate.py` had an escape hatch: when `jsonschema` was not installed it wrote one `ok`
note, `R-10.0 schema not enforced`, and carried on with every other check. The output then read
like a verdict, and the golden suite failed with `6 case(s) drifted in verdict, clause or rule
ID` — a message pointing at the fixtures, when the cause was a missing package. Six expected
sets assert `R-SCHEMA` precisely because a schema violation must be attributed to the clause
that owns the field; the skip removed a rule from six sets and looked, from the outside, like
the fixtures had moved.

A check that cannot run now fails: `validate.py` exits 2 and names the missing dependency,
`--no-schema` is the explicit way to say the skip is intended, and `tests/run_fixture.sh`
verifies the dependency before it runs a case. With the dependency present nothing about a
verdict changes; this is the failure mode of the checker, not a rule about reports.

Folded late: written as Unreleased between 0.10.2 and this release, and shipped in it — not in
`v0.10.1-draft` or `v0.10.2-draft`, first in 0.11.0, whose deposited archive carries the orphaned
heading. The record now sits where it belongs.

## 0.10.2-draft, 2026-12-22 — ERS-13 normative change: the bounds are computed at the effective size

**ERS-13 only.** Found while answering issue #2, not raised by it. The reporter asked whether the
`0.05^(1/n)` zero-count boundary and the `0.95` floor are *error-control* rules or *reporting-format*
rules, and if the former, which error rate they control. The answer is neither: they are terms of a
one-sided 95 % confidence bound on a binomial rate, so `0.05` is the tail of an interval and `0.95`
the level it must reach, there is no null hypothesis, and no multiplicity correction is claimed.
Unlike 0.10.1, this is not an execution patch: it moves a number every conforming report must
print, and a report's verdict moves with it, which is why the revision carries its own tag and
version DOI instead of shipping in `main` under a version string that still means the old rule.
Answering the question exposed two defects in this standard's own clause:

1. **`n` was the operation count.** Clopper–Pearson assumes independent Bernoulli trials, and
   ERS-2 exists because a cell's trials are clustered. Reading `n` as the operation count therefore
   computed every bound at a size the evidence does not license: 240 operations inside 30 episodes
   that all succeeded printed 0.05^(1/240) = 0.9876, where 30 independent units license
   0.05^(1/30) = 0.9050 — 8.3 points of confidence the report had not earned, which is the
   overconfidence ERS-2's whole column exists to prevent. This was a rule-level defect, not a
   documentation gap: a 240/240 cell could claim the floor from thirty episodes.
2. **The fill mark was a different interval family from every printed bound.** `at_floor` used a
   Wilson score bound (nominal coverage) while `upper95`, `lower95` and `attainable_max` used exact
   Clopper–Pearson. The two disagree in a thin crescent along the boundary — at 87 effective trials,
   86 successes gives a Wilson lower bound of 0.9501 and an exact bound of 0.9466 — so a report
   printing the exact bound and omitting the mark was failed by a rule that demanded it. 247 integer
   cells in `59 ≤ n ≤ 1200` disagree in that direction, none in the other.

Both are fixed. Every bound in ERS-13 — `upper95`, `lower95`, `attainable_max`, and the floor mark
— is now computed at the cell's effective size `n_bound`, with the count scaled alongside it,
`x_bound = k · n_bound / N`. The names are ERS-0's: `k` is a cluster count and `N` a trial count in
this standard, so a trial-sized quantity is called `n_bound` and its count `x_bound`, not `k_eff` —
the working name during this revision collided with the one symbol the series reserves, which is the
kind of collision a version is supposed to remove, not introduce.

`n_bound` is resolved from ERS-2's column and has **no endpoint at `N`**: the cell's `n_eff`, else
`N/deff`, else the **floor form's** own cluster count, else nothing. The floor form is one branch
with three triggers, because ERS-2 falls to `[k, N]` in three cases — a constant outcome (`ρ` has no
between-cluster variance to estimate), `k < 2` (`MSB` and `MSW` divide by `k - 1`), and Rung C,
which prints `[k, N]` and no point value. There is no branch at a pooled report-level `deff`:
`k` is required at every rung (ERS-4), so a cell that gets past the floor form is missing the
cluster count itself, which is an ERS-4 violation and an incomplete report (`R-13.23`) — not a
licence to assume independence. The least evidence is the last place to print the tightest bound,
and a pooled `deff` is not this cell's design effect: reading 84 units off it where 30 episodes
exist is the optimistic direction this revision removes.

`x_bound` is an integer and `k · n_bound / N` need not be. It is **floored, never rounded up**, and
the direction is the point: a lower bound rises with the count, so rounding up would raise a bound
the evidence does not carry. 234/240 at `deff = 2.4` is 97.5 effective successes out of 100, read as
97 of 100 — lower bound 0.924, no floor mark — where rounding to nearest would let half a success
buy the mark.

**What "exact" covers.** The bound is the Clopper–Pearson limit inverted at `(x_bound, n_bound)`,
which is exact for independent Bernoulli trials. Under clustering, `n_bound = N/deff` is a
variance-matched approximation and coverage is not controlled at 95 % in finite samples. The clause
now says both: exact at the size, approximate in the size — the same distinction ERS-2 draws when it
calls `deff` exact for a mean and not for a distributional distance.

> **Correction, 0.11.0 (defect D2).** The clause in the sentence above is false: ERS-2 drew no such
> distinction in 0.10.2, and this entry and ERS-13 are where the claim first appeared. ERS-2 now
> says what `deff` is exact for, and ERS-13 quotes it verbatim instead of asserting it from a
> distance. The sentence is left standing because this entry is the record of what 0.10.2 said; the
> correction is placed where the error is, not only where the fix is.

**Rules.** `R-13.19` reads the 59-trial limit at `n_bound`, so 240 operations at `deff = 2.4` are 100
effective trials and the floor is reachable, while the same operations at `deff = 8` are 30 and it is
not; `R-13.20` is new and fails a bound computed at a size the report's own `n_eff`, `deff` or
cluster table does not support — a report with independent trials (`deff = 1`) prints the
operation-count bound and is correct, so the rule is about the size the evidence supports, not about
the number `N`; `R-13.21` is new and fails an effective size above the operation count; `R-13.22` is
new and fails a cell `n_eff` that is not `N/deff` on the report's own numbers; `R-13.23` is new and
marks a cell with no `n_eff`, no `deff` and no `k` as incomplete — the cluster count's absence, which
is the one case where a cell genuinely has no size. `R-13.6`/`R-13.7`/`R-13.9`/`R-13.11` keep their
numbers and now compute at `n_bound`.

**Fixtures.** Three new rejected cases, all of which the previous rule accepted:
`rejected_floor_unreachable_silent` (a 240/240 cell inside 30 episodes, ceiling label removed),
`rejected_bound_at_operations` (a 0/240 cell's bound printed at 240 rather than 30 — 0.0124 where
the evidence licenses 0.0950), and `rejected_neff_rewritten` (the effective size doubled in the cell
and in the report, which must trip `R-13.22` **and** ERS-2's `R-2.10`; a fixture that asserted only
one would let either clause cover for the other). `tests/ers13_probe.py` pins the mark to the
effective size and to the rounding — 238/240 at `n_eff = 100` is 99 of 100 and must be flagged,
234/240 at the same size is 97.5 floored to 97 and must not — and asserts that a cell with no
`n_eff`, no `deff` and no cluster table is incomplete rather than read at `N`. Golden counts move
from 27 to 30 (5 accepted, 25 rejected).

**This is a normative change, not a correction of transcription.** 0.10.1 enforced what its text
already said, and no compliant report had a number to change. 0.10.2 changes a number a compliant
report must print: the same 0/240 cell over 30 episodes was correct at 0.0124 under 0.10.1 and is
correct at 0.0950 under 0.10.2, and a 234/240 cell that carried the mark at 240 trials does not
carry it at 100 effective ones. The draft series amends clause text in place, which is what a draft
is for, but the change is recorded here under ERS-13's name and the release takes a new version DOI:
a deposited DOI names the artifact it describes, and this artifact's arithmetic is different.

No clause number, no rung and no matrix cell changes, and no threshold value changes: 0.95 stays
0.95, 0.05 stays 0.05, and 59 stays 59 — read over effective trials, which is what it always meant.

`spec/` and `schema/clauses.json` read 0.10.2-draft. `CITATION.cff` and `.zenodo.json` are updated
with the new version DOI at deposit, since they describe the deposited artifact rather than the
working tree.

- **0.10.2-draft** deposited on 2026-12-22: version DOI `10.5281/zenodo.25524946`, concept `10.5281/zenodo.24982254`, archive `EEO-ERS-0.10.2-draft.tar.gz` sha256 `fd7c229b281b8a3538e8da1e91bbe8c14940e2123680d3b76f300570c09c0344`.

## 0.10.1-draft, 2026-12-22 — ERS-12 erratum: the three declared items become reachable

**ERS-12 only.** Reported as a public comment in the issue tracker, issue #1, against
0.10.0-draft. No clause text, no rung, no matrix cell, no threshold, and no existing fixture's
verdict changes. What changes is that the clause's own declaration is now enforced, and that six
fixtures hold it enforced from both sides.

- **The defect.** ERS-12's requirement names the planner interface, `K x I`, adaptivity, "the
  plan horizon, the replan rule, and the hardware behind any latency"; its verification requires
  a fixed planner to "print it equal to the budget" for `queries_actual`. The schema required
  only `candidates`, `iterations` and `queries_per_decision`, the `check` sentence published the
  same three, and the validator implemented that sentence. So all three items were declared and
  none was reachable: deleting `horizon_steps`, deleting `replan`, or deleting `queries_actual`
  from `accepted_wm` left the reference validator at ACCEPTED, and the 18 rejected fixtures never
  tested them. A verified clause whose three items nothing checks is a declared rule wearing a
  verified badge — ERS-9's own objection to free text, applied to ERS-12's own fields. That the
  omission sits in the `check` sentence is why it survived a release: the validator is written
  from that sentence, so the three layers agreed by agreeing with each other.
- **The fix, conditional where the quantities are.** `planner.search.required` gains nothing
  unconditionally. A plan horizon, a replan rule and a measured usage exist only where the
  planner searches: `direct` scores no candidate and replans nothing. So the condition sits on
  `planner` as `allOf[0]` — `if` `interface` is not `direct`, `then` `search.required` gains
  `queries_actual`, `horizon_steps`, `replan`. It is on `planner` and not on `search` because a
  JSON Schema subschema cannot see a sibling key. The condition is read off `interface` because
  that is the existence condition of the three quantities, not a correlate of them.
  `tools/validate.py` carries the same gate: `R-12.1b` (missing horizon), `R-12.1c` (missing
  replan rule) and `R-12.5a` (fixed planner prints no usage) fire only when the interface is not
  `direct`; `R-12.2`, `R-12.3`, `R-12.4`, `R-12.5b`-`d`, `R-12.8` and `R-12.9` are untouched.
  `schema/clauses.json`: the `check` sentence now names the three under the same scope.
- **Why not flat.** A flat `required` would make a `direct` report declare a horizon it does not
  have. ERS-8 states the rule for its own case — the standard does not ask a report to invent a
  number it does not carry — and the same rule applies here. An earlier draft of this erratum
  wrote the requirement flat; it was replaced before release, not after.
- **Cost, measured, not asserted.** No fixture was edited by hand. The 21 pre-existing fixtures
  keep their verdicts and their blocking clauses; each `report.json` moves one line, the sha256
  that pins `tests/fixture/generate.py`, because ERS-5 makes that script the recompute handle and
  the script gained cases. The three deletions that passed at 0.10.0 now return REJECTED on
  ERS-12.
- **Sentinels, in both directions.** Six fixtures are added. Four rejected: `rejected_planner_horizon`,
  `rejected_planner_replan`, `rejected_planner_fixed_noactual`, and `rejected_planner_masked`, in
  which the replan rule is deleted while `candidates x iterations` no longer equals the budget, so
  the two rules must both fire rather than one masking the other — the dispatch this erratum
  touched. Two accepted, which is the half that was missing: `accepted_planner_adaptive`, an
  adaptive planner whose `queries_actual` (300) is below its budget (384), which an equality check
  applied to the wrong branch would turn red; and `accepted_planner_direct`, with no horizon, no
  replan rule, no usage and no budget ratio, which a `required` list left flat would turn red.
  Over-tightening is as much a regression as loosening, and only one side had a sentinel before.
  Expectations name rule IDs, not clauses — `R-12.1b`, `R-12.1c`, `R-12.2`, `R-12.5a` — and
  `tests/run_fixture.sh` now compares the rule set alongside the verdict and the blocking clause,
  so attributing a missing horizon to a bare schema violation, or letting one rule hide behind
  another, fails the suite. `tests/field_crosscheck.py` gains the four field mappings, so the new
  cases stay tied to the clause that owns the fields. COUNTS: 21 to 27 golden, 5 accepted and 22
  rejected.
- **Also in this commit, and not ERS-12.** `tools/record_deposit.py` writes the registry row when
  the row is absent instead of requiring a hand-written `not deposited` placeholder. A
  placeholder is an intention dressed as a record — the object the registry stopped carrying when
  it was narrowed to adoptions and implementations — and a row written by the tool at the moment
  of the deposit carries its DOI in that same write, which is what makes "never publish a CFF
  pointing at an unresolvable DOI" true by construction rather than by discipline. Verified end to
  end on a copy of the tree: archive checked against `MANIFEST.json`, row inserted newest-first
  under `## Deposits`, changelog line appended.
- **Not changed here.** The comment's third finding — that the map from a model's latent to the
  quantity the planner scores is fitted, and that under 0.10 there is no field in which to declare
  it — is accurate, and is a requirement that does not yet exist rather than a rule that exists
  and fails. It is answered in issue #1 as a capability prerequisite to be weighed together with
  its experimental evidence, not folded into an erratum.
- **On the record.** Issue #1; the artifact the comment's experiment was archived under,
  `readout_sensitivity.json`, sha256
  `547249d50e6465c1a6d79b7b4c81a7cc6c626a0b8b19a22822a52f3196741b77`. The fixture samples keep
  citing `0.10.0-draft`: a sample report cites the version it followed, and ERS-10's check accepts
  any 0.10 version string, so no fixture string moved for this erratum.

- **0.10.1-draft** deposited on 2026-12-22: version DOI `10.5281/zenodo.25508145`, concept `10.5281/zenodo.24982254`, archive `EEO-ERS-0.10.1-draft.tar.gz` sha256 `31845eb4fa43f6acd6d0635270b2f222b0b3bab59590d9e56405c54ebf14dc3a`.

## 0.10.0-draft, 2026-12-17 — three conditional clauses: automated judges, planning budgets, seed dispersion

No change to ERS-1 … ERS-10. Three requirements are added for report shapes the 0.9 series did
not cover, each verified rather than attested, each conditional on the release making the claim
it prices.

- **ERS-11 — Calibrate the judge before you trust the number.** An automated judge owes a
  calibration table: human reference, `n`, the 2×2 counts, `κ` with an interval, raw agreement,
  and the two one-sided error rates. The validator recomputes all six from the four counts; a
  non-human reference fails outright.
- **ERS-12 — Name the planner and print its budget.** A success rate that depends on planning
  with a learned model owes its interface, `K × I` candidate sequences per decision, horizon,
  replan rule and the hardware behind any latency; success is reported per interface.
- **ERS-13 — Report seed dispersion and declare saturation.** A headline from stochastic runs
  owes its per-seed values and the aggregate it claims; a non-degenerate cell whose one-sided
  95 % Wilson lower bound reaches 0.95 is flagged `saturated` and cannot be cited as progress.

What forced the extension is measured, not stylistic. The published record now contains
evaluations scored by models (a frontier judge in this class reads video natively and posts a
64 % hallucination rate on open factuality), success rates that move by a third when the planner
changes at fixed weights (at least 55 % of reported failures across nine world-model settings
were search errors), and stability claims that are counts over ten seeds. None of these were
reportable in the 0.9 vocabulary, and all three are exactly the quantities a reader needs to
recompute the claim.

**Revision after review (same draft, before release).** Four points came back and are folded in:

- **ERS-11 is now verified against bytes, not against its own arithmetic.** The 2×2 is recomputed
  from a bound `reference_artifact` CSV (one row per labelled case, two 0/1 columns); a printed
  table that disagrees with its labels fails, an empty cell fails, and the interval's width is
  printed and checked against `upper − lower`. Human adjudication of model labels is allowed, and
  requires the protocol. No `κ` threshold: the width is what says whether the calibration decides
  anything, and a fixed line would be a target rather than a measurement.
- **ERS-12 separates the ceiling from the usage.** `queries_actual` is required for adaptive
  planners, must equal the budget for fixed ones, and `budget_ratio.basis` names which number the
  ratio divides. A "300×" computed on a budget the planner never spends is not the speed-up.
- **ERS-13's mark was renamed and its meaning corrected.** `saturated` implied the cell can no
  longer separate models; a one-sided lower bound at 0.95 says the cell is *confident at* the
  floor, which is a level, not a property of a pair. The field is `at_floor`, it must travel with
  the cell's `n` (the trigger point moves: 240 needs 97.5 %, 2,000 about 96 %), and the clause now
  says SHOULD on reporting the difference interval for comparisons inside a marked cell.
- **ERS-5's script list is resolved, not merely present.** A path that resolves to no file fails;
  an entry with `sha256` is checked against it. `tests/field_crosscheck.py` also fails on any
  top-level schema key that no clause owns, which is how `judges`, `planner` and `stability` had
  gone unverified from 0.9 to 0.10.

Fixtures after this revision: 17 golden cases (3 accepted, 14 rejected). The four added are
`rejected_judge_empty_cell`, `rejected_judge_artifact_mismatch`, `rejected_planner_actual` and
`rejected_script_missing`; `tests/ers13_probe.py` checks the floor from both sides, because no
accepted fixture contains a cell that reaches it.

Also in this release: `VERSION` moves to `0.10.0-draft`; `schema/clauses.json`,
`schema/ers-report.schema.json` and `tools/validate.py` carry the three clauses; four fixtures
are added (`accepted_wm`, `rejected_judge_no_reference`, `rejected_planner_budget`,
`rejected_seed_dispersion`), each rejected case failing on exactly the clause it is named for.
Counts and matrix are generated, never typed. No clause text in ERS-1 … ERS-10 changed, so
reports conforming at 0.9.1 remain conforming here.

**Second revision before release (same draft).** The clause set is unchanged at thirteen; three
of them gained the fields their scope implied:

- **ERS-0 states its scope.** The standard governs binary endpoints. A report whose only outcomes
  are continuous — latent prediction error, effective rank — has no trial unit and MUST NOT claim
  conformance; a report carrying both names the binary endpoint its decision consumes. Said out
  loud because a scope that is only implied lets every excluded report be read as compliant.
- **ERS-1 says whose rate it is.** `triple.attribution` marks a claim as the composite's or as one
  component's, and `component:<id>` obliges an ablation naming that component. A gain recorded for
  a system that gained it is right whichever part earned it; a gain recorded for one part without
  a run that removes the others is the composite's number wearing a component's name.
- **ERS-13 prints bounds instead of skipping ends.** A 0-of-n cell now prints the exact one-sided
  upper bound `1 − 0.05^(1/n)` and an n-of-n cell prints `0.05^(1/n)`; both ends used to be skipped
  as degenerate, which meant a 0/240 cell printed nothing while its bound was 1.2 %, and a 240/240
  cell was excused from the floor mark it satisfies by construction. Cells below n = 59 — the
  smallest arm that can reach 0.95, since `0.05^(1/n) ≥ 0.95` needs n ≥ 58.4 — print
  `attainable_max` or `floor_unreachable`, so a blank mark reads as a small sample and not a low
  level. `stability.training` makes the dropped-run problem arithmetic: `runs_started` must equal
  `runs_reported` plus the exclusions, and `runs_reported` must equal the printed seeds.
  `stability.comparisons` fails a comparison resting on interval overlap: 0/10 and 5/10 have
  overlapping exact intervals and a one-sided p of 0.016, so overlap is the wrong inference rather
  than weak evidence. `selection_rule` discloses pass@1 against best-of-k without judging either.
- **ERS-5's script binding and the four new rejected fixtures.** Four cases were added for the
  rules above, and the fixture suite now covers both ends of every bound it asserts.

- **0.10.0-draft** deposited on 2026-12-17: version DOI `10.5281/zenodo.25322878`, concept `10.5281/zenodo.24982254`, archive `EEO-ERS-0.10.0-draft.tar.gz` sha256 `e8862d729147c6adad235cf2072a26a33fe62c4652a1ce5e6d8b4bf4b34546b2`.

## 0.9.1-draft, 2026-12-17 — registry scope: adoptions and implementations only (no normative change)

No normative change: every clause, rule id, field name and fixture verdict is exactly as in
`VERSION` `0.9.1-draft`. What changed is what `registry.md` is for.

The registry now records **adoptions and implementations**, and nothing else. A row exists when
a release publishes EEO-ERS clauses at a declared rung with evidence a reader can open; a release
that has not adopted is simply absent, and absence is not a verdict. Rows and vocabulary that
recorded correspondence — an invitation sent, an answer given or withheld — are removed, and the
`status` column is reduced to `reference implementation`, `partial` and `complete`.

The rule this replaces was reasonable while adoption was hypothetical and wrong once it was not:
a status column that mixes "publishes the clauses" with "was asked and did not" answers two
different questions in one cell, and the second one is about a correspondent, not about
conformance. Retiring it is a scope change, so it is recorded here as a change to the registry's
definition rather than as a row being edited.

Tooling in the same commit, because the retired vocabulary is where these hid:

- `status` no longer carries `pending` or `declined`; the legend defines the three values above
  and states that absence is not a verdict.
- the `Clauses reported` cell no longer reads `asking for` or `asked for`; it carries clause
  numbers, or `—` when a release reports none.
- fixture counts are generated, not typed: `tools/gen_counts.py` writes them from
  `tests/golden/expected.json` and `tests/test_grid_arithmetic.py` into marked spans of
  `registry.md` and `README.md`, plus `COUNTS.json`, and `tests/run_fixture.sh` fails when they
  drift. The prose had said nine golden cases while the self-test exercises nine golden cases and
  eleven grid cases; both numbers are now printed by the script.

## 0.9.1-draft, 2026-12-16 — invitation recorded (no normative change)

No normative change. Every clause, rule id, field name and fixture verdict is exactly as in
`v0.9.1-draft`. What changed is one cell of `registry.md`.

The PhAIL v1.0 row moves from `not invited yet` to `pending, invited 2026-12-09`. The
invitation went by mail to the maintainers of `github.com/Positronic-Robotics/phail-paper`,
asking for ERS-2 and ERS-6, and no answer had arrived when this entry was written. `pending`
is the state the registry vocabulary already defines for "invited and not yet answered", so
the row now says what the mailbox says; before this commit it said the release had not been
contacted, which had stopped being true on 9 December. The annotation after the comma follows
the same form as `partial, by design` in the EEO-Archive row.

The invitation itself is not published here. It is mail, as the README adoption paragraph
says, and a thread that has produced no answer is not an artefact.

No answer by 2027-01-05 leaves the row at `pending`. Silence is not an outcome the vocabulary
has a state for, and inventing one would record a decision nobody made.

## 0.9.1-draft, 2026-12-09 — first DOI

No normative change. The 0.9.1-draft tag was deposited manually at Zenodo as a Technical
note under CC BY 4.0: version DOI `10.5281/zenodo.24982255`, concept DOI
`10.5281/zenodo.24982254`. The deposit holds one archive of the tag, sha256
`585c8cce4e819cc829aa2cafb8ac573d602e198ec71ccedc8a09170d7837effc`, the same archive
GitHub serves for that tag.

`CITATION.cff` now carries the concept DOI and the citation block in `README.md` names both
DOIs. A tag cannot contain the version DOI minted after it exists, so that DOI is recorded
here, in `registry.md` and in the release notes instead.

The deposit's "no normative change from 0.9.0-draft" is checkable rather than asserted:

```
git diff v0.9.0-draft v0.9.1-draft -- spec/ schema/ tools/
```

returns version strings only (`0.9.0-draft` → `0.9.1-draft`) and no change at all under
`tools/`.

**Known defect in the deposit.** `MANIFEST.json` inside `v0.9.1-draft` still says
`"version": "0.9.0-draft"` and lists
`contributions/2026-12-07-invite-phail.md`. Both were true of nothing: the field was
stale when the tag was cut, and the file was withdrawn two commits later. The deposit is
not being replaced, because the DOI binds those bytes and a reader verifying the archive
against GitHub must get a match; instead the manifest is now generated by
`tools/gen_manifest.py` and checked in CI, so the next tag cannot carry either defect. The review rounds 1–4 — the `resolution_min` equality, Rung C taking `k` and
`N`, the `k = 1` routing, the narrowed degenerate-resampling rule — sit inside
`v0.9.0-draft`, not between the two tags.

## 0.9.1-draft, 2026-12-08 — deposit metadata

No normative change. Every clause, rule id, field name and fixture verdict is exactly as in
0.9.0-draft. What changed is the version string, and only where it must be consistent with a
tag: `VERSION`, `CITATION.cff`, the five spec headers, `schema/clauses.json`, the README
status line and citation form, the fixture `ers_version`, the matrix header, the registry row.

Added `.zenodo.json` so the first deposit carries the Observatory as creator and this
standard as its title, rather than Zenodo's defaults (repository name and the GitHub account
that happened to be logged in). `related_identifiers` stays empty until the rationale paper
has an arXiv DOI; the relation is `isDerivedFrom`, and it is added by editing Zenodo metadata,
not by moving a tag.

## 0.9.0-draft, amendments of 2026-12-07 (review round 4)

Two of these fix checks that could not fail; one fixes a check that could flip its own verdict
at the tie it was written to adjudicate.

**ERS-6 (silent verdict flip).** The count check compared through float. `s/R` is generally
not binary-representable (`17/400 = 0.0425`), and `round` is half-to-even, so `round(0.0425, 3)`
returns `0.042` — the wrong answer at exactly the tie the check exists to decide, while the
suite still read green because the fixture happened to sit on that tie. Rounding is now
`(2·s·10^d + R) // (2R)` in integers, and the printed rate is read from a second parse with
`parse_float=Decimal` so its digits survive `json.load`. `rejected_rate_tie` pins the case:
`17/400` printed as `0.042` is REJECTED, printed as `0.043` is ACCEPTED, and `67/1600`
printed as `0.042` is ACCEPTED — same digits, two levels, two verdicts.

**ERS-6 (a check that could not fire).** `attainable_max > α` is impossible: `attainable_max`
is by construction the largest grid value below `α`. The condition is replaced by
`attainable_max == 0`, which is the case that actually bites — `α` below the finest grid step,
e.g. `α = 0.001` at `B = 999`, where no `p` the test can emit is below `α` and the test cannot
reject at its own level on any data. `B ≥ 999` fixes the step, not the relation between the
step and `α`.

**ERS-6 (counts mandatory where they exist).** `successes` is MUST at A− and A, MAY at B and
C. Without it the check falls back to the branch that, at `R·10⁻ᵈ ≥ 1`, accepts every printed
rate — so the exact comparison has to be mandatory at the rungs that have the data, or a
benchmark can opt out of it by not printing a count.

**ERS-1 (per cell, not all cells).** †"Every cell holds one cluster" missed mixed suites: ten
cells with one cluster and forty with a hundred do not trigger it, yet those ten per-cell `ρ`s
are equally unidentifiable. The gate is now per cell and coupled to the estimand: a per-cell
rate with **any** singleton cell fails; a population average with every cell a singleton is
the correct structure and only needs the declaration. `rejected_mixed_singleton_cell` pins the
mixed shape. At Rung C the declaration is required rather than inferred: `k/m = 1` is a mean
over cells, and `k = 16` across 16 cells can hide one cell with two clusters and one with
none, so a per-cell claim without the declaration returns *not satisfied*.

**ERS-3 (digest first).** `evidence_sha256` is now the MUST and an immutable address (DOI,
commit-pinned URL) the SHOULD. A mutable URL whose bytes are hashed is stronger evidence than
a pinned URL with nothing to compare against, so a report that supplies the digest is no longer
rejected for the shape of its link; a pinned URL without a digest gets a warning instead of a
pass by default.

**RELEASE.** The DataCite inverse of `isDerivedFrom` is `IsSourceOf`, not `IsSupplementedBy`;
noted for the paper-side record, in case the two are ever registered in both directions.

**Suite.** ACCEPTED fixtures now assert their **warning set**, not only the absence of a
blocking clause: a compliant-but-warned release must not read the same as a clean one. The
counts (2 accepted, 7 rejected) are printed by the script, not typed into prose.

## 0.9.0-draft, amendments of 2026-12-07 (review round 3)

Three of these correct regressions introduced by round 2; the rest close gaps round 2 left.

**ERS-6 (regression).** `rate × R ∈ ℤ` rejected every correctly rounded rate. A rate is a
count divided by `R` and printed to `d` decimals: `67/1600 = 0.041875` prints `0.042`, and
`0.042·1600 = 67.2`. Replaced by two admitted checks — with `successes` printed, `rate` must
equal `s/R` rounded half-up to `d` decimals exactly; without a count, `rate` must lie within
half a unit of some `c/R`, which is informative only when `R·10⁻ᵈ < 1`. `replications` also
gains a declared level, `replications_basis` (`per-cell | per-policy | pooled`): a per-cell,
a per-policy and a pooled rate sit on three grids (`400, 1600, 3200` for a 400-split
four-object table), and a count borrowed across levels is off by a visible amount.
`tests/test_grid_arithmetic.py` pins the arithmetic, including both cases that motivated the
correction.

**ERS-6 (asymmetry).** `attainable_max` is a ceiling on what a `p` can be, not on what an
observed rate can be. A Type-I rate above it is now a **warning** with an explanation — the
signature of a null that is not exactly exchangeable under pooled resampling — not a failure.
Only `attainable_max > α` fails, because that grid cannot reject at `α` on any data.

**ERS-1 (regression).** The one-cluster-per-cell gate was keyed on
`triple.cell == triple.cluster_unit`. RoboTwin's shape — a `(policy, task)` cell, cluster
unit `task` — holds one cluster per cell while the two strings differ, so the gate missed
exactly the configuration that produced the 2.9 error. The gate is now **structural**:
distinct clusters per cell counted off the cluster table, and every cell holding one triggers
it, string equality or not. `rejected_cell_is_cluster` was rebuilt to that shape.

**ERS-9.** `borrowed_rho` is the only legal channel for a number measured elsewhere, and it
now carries the discipline a reported number carries: `rho_source_triple`
(`trial_unit`/`cluster_unit`/`estimand`) and `rho_comparability`. Without them the clause is
the 1.7 error with a citation attached. `rho_hi` must be `≥ ρ`, not `>`: on a degenerate cell
a bootstrap upper bound can sit exactly on the point estimate, and equality is flagged, not
rejected.

**ERS-3.** Attestation evidence must be immutable — a DOI, a commit-pinned URL, or
`evidence_sha256`. A mutable URL can be rewritten the day after the attestation to say what
the attestation says.

**Annex A.8.** Frequency grid and `p`-grid separated and re-stated; the rounding comparison
expressed in rate units — the round-2 wording compared a count-unit deviation against a
rate-unit tolerance, a unit error inside the annex that exists to prevent unit errors.

**Suite.** `run_fixture.sh` runs the grid regression; `field_crosscheck.py` covers **every**
rejected fixture and fails if a rejected case in `expected.json` has no entry, so the
cross-check can no longer silently cover less than the suite does. The suite's counts are
printed by the script and are no longer typed into prose.

## 0.9.0-draft, amendments of 2026-12-07 (review round 2)

Amendments inside the draft series, recorded per clause as `spec/ERS.md` requires. No
clause is added, retired or renumbered; every ID keeps its meaning.

**ERS-0 / terms.**
- The Cell definition was **inverted** relative to the Cluster definition and to
  `spec/rungs.md`: it said a cell is a cluster when the estimand is the cell's own rate.
  Corrected to the only reading the rest of the document supports — a cell is the cluster
  only when the estimand is a population average over cells, and is the stratum when the
  estimand is its own rate. The inversion is the exact error the standard is written to
  prevent, so it was also made mechanical (below).
- New term **single cluster per cell** (`cell == cluster_unit`), with the two consequences
  that follow: `single_cluster_per_cell` MUST be true, a population-average estimand MUST
  be declared, and a per-cell design effect MUST NOT be presented.
- **ACCEPTED** is now defined: every applicable MUST satisfied in its own verification
  state, with attested clauses satisfied by a signed, dated statement whose evidence
  resolves — never counted as recomputation, never treated as missing.
- Rung C input corrected to "`k` and `N`" everywhere (it was `k` alone in one place and
  `k` + `N` in another; the rung's own output is `[k, N]`, which `k` alone cannot print).

**ERS-1.** Fields gain `triple.single_cluster_per_cell`. New rules R-1.3/R-1.4: a report
whose cell is its cluster must say so, must declare a population average, and may not
report a per-cell design effect. `estimand_form` is now required when the released clusters
differ in size (the condition under which the two forms are different numbers) rather than
whenever the units differ.

**ERS-2.** The 0.01-absolute tolerance on `ρ` and the 2 %-relative tolerance on `deff`
could not both hold: at `ρ = 0.198, J = 8`, a `ρ` at the edge of its band moves `deff` by
2.9 %. Split into two independent checks — agreement with the recomputation (0.01), and
internal arithmetic exact to rounding on the report's own `ρ` and `J`. The interval is
checked for self-consistency (ordered, non-empty, containing the reported `ρ`); containing
the recomputed `ρ` is now a warning, since a percentile bootstrap need not bracket its own
point estimate. `k ≥ 2` stated as a precondition; `k = 1` routes to the floor form.

**ERS-4.** Rung C artifact set is `k` and `N`; Rung A- counts are one row per cluster, so
the row count is `k` (it was checked against `N`, which is the per-trial check). New
binding rule: every declared artifact carries a `sha256` digest that the validator
recomputes — a verified claim has to point at bytes.

**ERS-6.** `resolution_min` was a "not larger than" bound, which admitted a resolution
finer than the grid can produce; it is now an equality, `1/(B+1)`. New required field
`attainable_max` — the largest `p` the grid can print while still rejecting at `α`
(`2/51 ≈ 0.039` at `B = 50`, `0.049` at `B = 999` under `<`), which is the quantity that
bounds a nominal test. `replications` added, because the Type-I rate is a frequency whose
resolution is `1/R`, not the `p`-grid's `1/(B+1)`; the two were being conflated.

**ERS-8.** At Rung C the clause now asks for the rule and an exclusion declaration, not a
count of degenerate cells the rung's artifacts cannot contain.

**ERS-9.** `budget.basis` is an enumerated token (`floor_k | rho_hi | borrowed_rho`);
`rho_hi` and `borrowed_rho` require `rho_hi` and `rho_source`, and `floor_k` fails wherever
a budget is presented. Free text could not be checked, which made a verified clause behave
like a declared one.

**ERS-10.** `conformance_target` is a required field, enum `benchmark_report` only, and the
standard now names its conformance target in *Status of this document*.

**Annex A.** `k ≥ 2` precondition on A.2 and A.5 (both divided by `k − 1`); the harmonic-mean
alternative for `J` removed, because it answered a hypothetical while the validator had to
check one number — `J` in `deff` is the `J` in `units.J`, and `n₀` when sizes differ;
bootstrap drop rule narrowed to `p̄ ∈ {0, 1}` (a replicate with internally constant but
mutually different clusters has `ρ = 1`, defined and informative, and dropping it truncated
the upper bound); A.8 split into `resolution_min` (p-grid step, equality) and
`attainable_max(α)`.

**Ladder.** `spec/rungs.md` loses its unregistered `ERS-9a` label and becomes the
normative annex referenced by ERS-9; inputs at C are `k` and `N`; `SS` → `ESS`; the
artifact identifier is an input at A-; a `C → B` row added; and the annex now states in
words that rungs describe artifact conditions, not quality.

**Validator and fixtures.** Schema violations are attributed to the clause that owns the
field (`schema_root_clause` in `schema/clauses.json`) instead of to ERS-10: the previous
`rejected_missing_triple` case was rejected with ERS-10 in the first finding and ERS-1 in
the second, so the suite's claim "each rejected by one clause" was false and the printed
reason named the wrong clause. The suite now asserts the *set* of blocking clauses per
case. Fixtures gain further cases, beginning with `accepted_floor_k1`: one cluster per cell at Rung C,
which is the shape a per-task statement takes, and which must be ACCEPTED rather than
crash on `MSB/(k − 1)`.

**Matrix.** The generated matrix now derives its own counts (eight clauses applicable at
C, two conditional) and prints each conditional cell's actual condition; the hand-written
"six of the ten" that contradicted its own table is gone.

## 0.9.0-draft — 2026-12-07

First public draft, extracted from Appendix A of the technical report and made
self-sufficient. Ten clauses, four rungs, three verification states, one validator, four
golden rejections.

### What was added relative to the report's Appendix A

- **ERS-0 (new).** Terms are normative: trial unit, operation, episode, cell, cluster,
  stratum, triple, clock, booking, rung, verification state, certified floor, envelope.
  Appendix A assumed these; a standard cannot. The cell/cluster distinction in particular
  is the one that most level errors in this area turn on, so it is defined before it is used
  (ERS-0 §0.1).
- **Rung A- (new).** Appendix A's ladder had three rungs and put RoboTwin at "A, if rows ship".
  Both were wrong in the same direction: per-cluster counts identify `ρ` exactly for a
  binary outcome, because `MSW` is pinned by the rates (Annex A §A.2), so the rung between
  B and A is a real rung and not a conditional claim. ERS-9 and `spec/rungs.md` §2 carry it.
- **Verification states (new).** Verified / attested / declared, assigned per clause
  (ERS-0 §0.3). Without them a validator can only spell-check, and the standard degrades
  into marketing.
- **Clause × rung matrix (new).** `spec/matrix.md`, generated from `schema/clauses.json`.
- **Schema and validator (new).** `schema/ers-report.schema.json`, `tools/validate.py`.
- **Numbering (new).** `ERS-1 … ERS-10`, permanent (ERS-10).

### Corrections carried over from the report's revision 7.1/7.2

- **ERS-2, ERS-9.** The floor direction is `n_eff ∈ [k, N]`, not `n_eff ≤ k`: `k` is the
  bottom of the interval, since `n_eff → k` as `ρ → 1`. The report had this backwards
  through revision 7.0; the standard states the corrected form and the validator rejects a
  Rung C report that prints a point estimate (`R-2.2`, `R-2.2b`).
- **ERS-2.** `n_eff = N/deff`, never `J/deff`. The validator catches the unit error by
  computing both and rejecting when the reported value matches the wrong one (`R-2.10`).
- **ERS-2.** Pooling rule must be named: variance ratio or Fisher-z average. They are
  different estimands, and the report itself uses one and prints the other as a cross-check.
- **ERS-9.** A Rung C report that spends the certified floor on a budget is rejected
  (`R-9.3`). This is the error the report diagnoses in §4.4 and in its own revision 7.0,
  and it is the one golden case that exists to keep it from coming back.
- **ERS-6.** `B ≥ 999` and the attainable resolution printed beside every Type-I rate,
  because a coarser grid caps the rate and turns a calibration into an artefact.

### Deliberately not included

No required estimator beyond the default, no required leaderboard layout, no
reproducibility certification, no quality threshold. See `rationale.md` §"What was
deliberately left out".

## Known limitations of this draft

- The validator checks the *shape* of an attestation, never its truth. A benchmark can
  attest falsely and still pass; the reader's check is the evidence link, and the standard
  says so instead of implying otherwise.
- `R-4.x` requires artifacts as CSV or JSON at a declared path; a release that serves
  artifacts over an API is not yet accommodated.
- The matrix treats "conditional" cells as satisfied when the corresponding claim is absent.
  A report that claims p-values and omits the table fails; a report that claims none passes.
  This is intentional, and it is the clause most likely to be argued with in review. Since the
  `vacuous` label, a reader can at least see which clauses passed that way, and a design issue asks
  whether the trigger should be a required declaration with an explicit negative value instead.
