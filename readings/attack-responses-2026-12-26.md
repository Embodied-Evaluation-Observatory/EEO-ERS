# Answers to the six open attacks, 1.0.1

Six issues, six answers, one release. Each answer is a disposition in `ATTACK.md`'s sense — a patch or
a refusal with a reason — and each says in prose what a verification state does not carry. None of
them adds a field, raises a threshold or narrows an acceptance set: `python3 tools/acceptance_delta.py
--all --base-rev 73fb265` measures zero on every surface, and that measurement is in the changelog
rather than in a sentence here.

The sixth is the editor's own finding about Rung B, which is not one of the six and is filed
separately; it is named at the end because its exhibit changes what the 1.1.0 decision has to cover.

The bodies below are the comment text for each issue. The exhibit request is shared.

---

## #3 — Schema: `additionalProperties: false` creates a future-extension hazard

**Accepted, as a documentation defect, not a schema defect.** The closure is deliberate and stays.
What was missing is any place a reporter could read what the closure means. `CONTRIBUTING.md` now
answers Q1–Q4:

- **Q1.** Fifteen data objects are closed, listed with JSON Pointers in `spec/closure-impact.md`, and
  that document is generated from the schema pair rather than typed. The criterion is not editorial:
  an object is closed when a clause enumerates its fields.
- **Q2.** There is no extension mechanism today — no `extensions` namespace, no `schema_version` with
  a migration path. An `extensions` object with a declared naming convention is the leading candidate
  and **remains undecided**, because the trade it makes (add a field without a release, at the cost of
  a decidable field set) is the same decision as #7's negative declarations, as the rung a model-based
  release belongs to, and as the five status fields #8–#11 ask for.
- **Q3.** The validator rejects and names both the object and the key; the guide now shows the two
  messages side by side, so "the schema does not know this field" is visibly different from "the
  schema knows this field and refuses this value". Unknown fields do not warn.
- **Q4.** Adding a field is a versioned act, and that is now stated: clause text, `clauses.json`, the
  regenerated closure map, the matrix and the fixtures move together.

**Why not a field now.** `tools/whatif_triggers.py --corpus` prices a schema change against 32
reports, 6 accepted, all from one generator. What a new field costs a release outside this tree is
unmeasured here, and an unmeasured cost is not a reason to raise a threshold in a patch release.

**Still needed from this issue:** which of the three mechanisms is preferred, with a reason. That is
what the 1.1.0 decision turns on, and the editor should not decide it alone.

---

## #7 — ERS-6, 7, 11, 12, 13: should an absent claim be required, or may it stay an omission?

**Accepted as a design question, dispositioned as prose, not as a schema change.** The proposal is
right that vacuity is today an observation the validator makes rather than a declaration the report
makes, and right that it cannot be fixed clause by clause: four ad-hoc enumerations would be a list
drawn by attention.

**What 1.0.1 does.** ERS-6 and ERS-7 carry a paragraph — *what `vacuous` does not carry* — stating the
only thing the label means: the trigger field is absent, so the clause was not entered. It does not
mean the clause is inapplicable, and it does not mean the release claims nothing; a reader of the
report alone cannot tell, and only the validator's console line says which silence this is.

**What it does not do.** Q1 (the criterion) and Q3 (where a negative declaration lives) are unanswered.
The editor's candidate criterion is in the issue — claim-triggered for ERS-6/ERS-7, component-triggered
for ERS-11/12/13 — and ERS-7 is the case a reviewer should argue with first, as the issue says. Q3 has
a real alternative on the table (an attestation carrying the negative, no new field, closure
unchanged) with costs the issue already prints. Choosing between them decides the schema shape, and
choosing wrong costs a second release.

**Therefore:** 1.1.0, one status mode, one probe per clause (`absent → REJECTED`,
`negative → ACCEPTED`), regenerated closure map, one acceptance delta covering all of it.

---

## #8 — ERS-3: attested preregistration cannot declare timing direction

**Accepted. The exhibit reproduces.** Two reports, one with a record dated before the run and one
dated after the results, return the same `attested` state; `registration_timing` inside
`preregistration` fails `R-SCHEMA` because the object is closed. `attested` records that a date and a
signature exist, not which way the date points — compliance signal intact, discriminating information
absent.

**What 1.0.1 does.** ERS-3 carries the paragraph. `registration_timing: prospective | retrospective |
unavailable` waits for the minor version, with a probe: a report declaring `retrospective` is still
`attested`, but the state now carries the direction, and omission at A or A- fails.

---

## #9 — ERS-11: `verified` collapses "uncomputable" into "not tested or failed"

**Accepted, and the diagnosis is exact.** When the original items no longer exist, `κ` is not
unreported but uncomputable, and the report has no field in which to say so. The absence reads as
`not satisfied` — the same signal as "not tested" and as "tested and the number is missing".

**What 1.0.1 does.** ERS-11 carries the paragraph: `verified` means `κ` was recomputed from the
reference artifact on the bytes, where those bytes exist and resolve. It does not mean `κ` was
computed, and it does not mean the data precondition holds. `kappa_status: computed | unavailable_cost
| unavailable_data` waits for the minor version, with the scope statement the issue asks for when
`unavailable_data` applies.

---

## #10 — ERS-13: seed dispersion assumes retrainable checkpoints

**Accepted, and it is the same defect class as #9 with a different precondition.** For a frozen
third-party checkpoint, seed dispersion is not unreported; the seeds cannot be sampled at all, because
the weights are one fixed version. Two mechanisms make the state misleading, and both are recorded:
the clause states no precondition, and the closed seed block leaves no field in which to declare that
the precondition fails — `seed_status` and `dispersion_status` each fail `R-SCHEMA`, as the issue
found.

**What 1.0.1 does.** ERS-13 carries the paragraph: `declared` does not carry that the seeds could have
been sampled. The clause presupposes that weights can be resampled from the same configuration; where
that fails, the point estimate is a point estimate and not a stability claim that failed, and the
release should say so in the free text of its ERS-13 attestation.

**What waits.** `seed_status: retrained | frozen_pretrained | unavailable`, with the checkpoint source
and version required when `frozen_pretrained`, and the rule that `seed_dispersion` may then be
`unavailable` rather than read as missing. Same minor version as #8, #9, #11.

**One thing this answer does not claim.** The clause's floor arithmetic is unaffected: a cell of
twenty frozen-checkpoint trials still cannot license a rate above its one-sided bound, and a release
that cannot sample seeds does not thereby earn a weaker floor. The declaration it needs is about
provenance, not about resolution.

---

## #11 — ERS-12: K × I verification assumes instrumentable planners

**Accepted, and the distinction the issue draws is the one that matters.** This is not #1's defect: #1
was that `queries_actual` had no field, so the number could not be declared; here the field exists and
the *object to be recomputed* does not, because a closed API returns an action and not its search.
Reachability and observability are different failures, and fixing #1 does not fix this one — the issue
says so, and that sentence is the reason this is a separate answer rather than a footnote.

**What 1.0.1 does.** ERS-12 carries the paragraph: `verified` does not carry that the planner's
internals were observable. `verified` means `K × I` was recomputed from a published artifact; where no
artifact can exist, the absence is not a finding about the planner's cost, and a reader should not read
it as one.

**What waits.** `instrumentation: full | partial | black_box` on `planner.search`, with the API
provider and version required when `black_box`, `queries_estimate_basis:
"upper_bound_from_candidates"` allowed for an estimate, recomputation skipped rather than failed, and
that planner's state marked `declared` rather than `verified`. Same minor version.

---

## The exhibit request, to all six

`ATTACK.md` asks for a reproduction — "a command, a file, or a report JSON that anyone can run". All
six issues describe their observations in prose; three quote the validator's message without a
transcript. Please attach, per issue:

1. the probe JSON (or the two, where the claim is a comparison),
2. the command line that produced it,
3. the validator's output, from the verdict line to the tally, unedited.

The reason is not procedural. This repository's own Rung B finding was made visible only by running the
probe — the level turned out to be unreachable, which no reading of the spec had revealed
(`python3 tools/probe_rung_b.py`, `readings/phail-rung-b-clause-defect.md`). A transcript is how a
claim about a tool becomes checkable by the next person, including by us.

---

## Standing, corrected

**External, and counted:** #3 (schema extension policy, 2026-12-22), #8 (zhigang2010, ERS-3 timing),
#9 (zhigang2010, ERS-11 κ), #10 (Pingruo2015, ERS-13 frozen weights), #11 (Pingruo2015, ERS-12 closed
planner). Five external substantive reviews, none of which changes this project's eligibility: branch
(b) was met on 2026-12-22 by the earliest disposition and a later review does not move that date
(§0.9). They thicken the record and move nothing else.

**Editor-authored, and not counted:** #7 (design proposal, 2026-12-23) — its own text says so:
"authored by an editor … it does not count as the external substantive review that `ERS-0` §0.9 branch
(b) requires". It is an invitation to review, answered here as a design decision still open, and an
earlier draft of this file called it external. That was wrong, it is the one sentence in this document
that touches §0.9, and a claim row built on it would have been a false external assertion. Corrected
before it reached `status.json`, which is the only reason it is worth writing down.

**Editor-authored, and separately filed:** the Rung B finding (`ATTACK: clause spec/rungs.md §3`).
It attacks the standard, not a third party, and it is numbered in the defect ledger as D7 because the
defect shipped in five deposited versions.

## Credit owed

- **1.0.1 answered #8, #9, #10 and #11 without naming anyone.** `ATTACK.md` ("What we owe you") asks
  the entry for the answering version to name the sender by public handle, and the 1.0.1 entry names
  issues only. Those bytes are deposited, so the line lands in 1.1.0: `zhigang2010` for #8 and #9,
  `Pingruo2015` for #10 and #11 — recorded as "1.0.1 answered them unnamed", not as if the credit had
  been given.
- **D7 — self-filed, ATTACK issue #12, editor-authored.** The ledger attributes each item to the issue
  that reported it (D1 to #3, D3 to #6); #12 is the report for the rung-B defect, and its state is the
  item's status until 1.1.0 answers it with a patch.
