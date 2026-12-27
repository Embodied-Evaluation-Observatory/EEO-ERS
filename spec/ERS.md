# EEO-ERS — Reporting Standard for Real-Robot VLA Benchmarks

**Version** 1.0.0 · **Status** released, 2026-12-25 · **Normative**

**Editor** Embodied Evaluation Observatory · **Supersedes** the draft clauses in
Appendix A of the EEO technical report, revision 7.2 (that appendix is now the informative
rationale, not the normative text).

This document is the standard. It is written to be read and applied without the paper:
each clause states one requirement, the artifacts that satisfy it, how a third party
checks it, and the rungs at which it applies. Where a clause needs a formula, the formula
is here or in Annex A. Where it needs a definition, the definition is in ERS-0.

## Status of this document

**Normative parts.** The normative parts of this specification are ERS-0 (*Terms*), ERS-1
through ERS-13 (*clauses*), the compliance ladder (`spec/rungs.md`), and Annex A
(*Estimators*). Everything else — this preamble's examples, `rationale.md`, `registry.md`,
the worked fixtures in `tests/golden/`, and the technical report the standard grew out of —
is **informative**. An informative part cannot create an obligation, and where an
informative part and a normative one differ, the normative one governs.

The key words MUST, MUST NOT, SHOULD, and MAY are to be interpreted as described in
RFC 2119 and RFC 8174.

**Conformance target.** The conformance target of this specification is a **published
benchmark report** — the document and artifact set a benchmark releases alongside its
numbers. A report conforms at Rung A, A-, B, or C when it satisfies, at that rung, every
MUST of ERS-1 through ERS-13 that applies there, each in the verification state its clause
declares (ERS-0 §0.3). The conformance report is one JSON object of the shape
`schema/ers-report.schema.json` names, and it declares that target in its
`conformance_target` field; 0.9 recognises `benchmark_report` and nothing else. A
leaderboard, a model card, or a dataset release is **not** a conformance target in this
series: it may cite a conforming report, but it cannot itself conform.

A report is *compliant* when every applicable MUST at its declared rung is met, and it is
*conformant with a clause* only when the clause's own verification state is satisfied.

Clause identifiers are permanent. `ERS-7` is `ERS-7` in every future version; if a clause
is retired, its number is retired with it and the text is kept in `spec/retired/`, never
reused and never renumbered (ERS-10).

---

## The clause set

| ID | Requirement | Title | Verification | Rungs |
|---|---|---|---|---|
| ERS-1 | MUST | Declare the triple before the number | declared | A, A-, B, C |
| ERS-2 | MUST | Print the effective-size column | verified | A, A-, B, C (floor form at C) |
| ERS-3 | MUST | Pre-register the scoring | attested | A, A-, B, C |
| ERS-4 | MUST | Ship artifacts sufficient for third-party recomputation | verified | A, A-, B, C (set narrows) |
| ERS-5 | MUST | Make the headline recomputable | attested | A, A-, B, C |
| ERS-6 | MUST | Calibrate the null and print the table | attested | A, A-, B (C if tests are reported) |
| ERS-7 | MUST | State annotation provenance and run the sensitivity | attested | A, A-, B (C if classifier-derived) |
| ERS-8 | MUST | Handle degenerate cells explicitly | verified | A, A-, B, C |
| ERS-9 | MUST | Report the rung, name the estimator, never spend the floor | verified | A, A-, B, C |
| ERS-10 | MUST | Version the standard and open it to comment | declared | A, A-, B, C |
| ERS-11 | MUST | Calibrate the judge before you trust the number | verified | all, conditional on an automated judge |
| ERS-12 | MUST | Name the planner and print its budget | verified | all, conditional on planning with a learned model |
| ERS-13 | MUST | Report seed dispersion and declare the floor | verified | all, conditional on seeds or a run diagnostic |

The generated matrix with cell-by-cell notes is `spec/matrix.md`; it is produced from
`schema/clauses.json` so the two cannot drift.

---

## ERS-1 — Declare the triple before the number (declared)

**Requirement.** Every reported rate MUST state its trial unit, its cluster unit, its
cell, its estimand (per-cell rate or population average; participant-average or
cluster-average when they differ), its clock `τ`, and its booking rule (censoring or
ghost). MUST NOT print a rate whose triple is only recoverable from the code. When the
cell is the cluster, the report MUST say so (`single_cluster_per_cell`) and MUST NOT
present a between-cell share as a per-cell design effect. A rate measured on a system
with more than one moving part MUST also say whether the claim is about the system as run
or about one of its parts (`triple.attribution`), and a claim about one part MUST be
accompanied by a run that removes it; otherwise the number belongs to the composite and
is reported as the composite's.

**Fields.** `triple.trial_unit`, `triple.cluster_unit`, `triple.cell`, `triple.estimand`,
`triple.estimand_form`, `triple.clock.tau_s`, `triple.clock.event`,
`triple.booking.failure`, `triple.booking.censoring`, `triple.single_cluster_per_cell`,
`triple.attribution` (`composite`, or `component:<id>`). All eleven are declared in
`schema/ers-report.schema.json`; `triple.attribution` was named here and missing there until
0.11, and the open object accepted it by accident — see ERS-0 §0.7 on why an object may no
longer be open.

**Verification (declared).** The validator checks that all nine triple fields are present,
and that the estimand names one of the two forms whenever cluster size can be informative
— that is, whenever the released cluster table shows clusters of unequal size. It cannot
check that the declaration is *true*; it can check that it is *complete*, which is what
stops a rate from being about nothing in particular. The attribution is checked the same
way: `component:<id>` obliges an ablation that names the same component, and a claim
without one fails. Absent the field, the claim is read as the composite's, which is the
conservative reading — a gain recorded for a system that gained it is right whichever part
earned it.

**Which values the field admits, and which rule says so.** `attribution` is `composite` or
`component:<id>`, and until 0.11 the validator enforced something narrower than the schema
stated: it inspected the string only when it began with `component`, so `whole-system` and
`Component:arm` were accepted, and the schema — open at the time — admitted any string at all.
Declaring the field (defect D4) makes the schema say what this clause says, and the acceptance
consequence is recorded as row 16 of `spec/closure-impact.md` rather than assumed away: a report
writing `whole-system` is accepted at `0.10.2-draft` and rejected here. The rule that fires now
is `R-SCHEMA`, not `R-1.4` — the value fails the declared shape before the attribution check
reads it. Same verdict, different rule ID, and a reader diffing rule IDs between the two
versions is owed that sentence.

**The mechanical gate.** The gate is on the structure, not on the spelling of two strings.
`cell == cluster_unit` is only a proxy: a `(policy, task)` cell whose cluster unit is `task`
holds exactly one cluster per cell while the strings differ, and that is precisely the
configuration that produced the 2.9 effective-rollout error.

The gate is therefore counted, per cell, off the cluster table, and it is coupled to the
estimand:

- `estimand` is a per-cell rate **and any cell holds exactly one cluster** → FAIL. One cell
  is enough: in a mixed suite of ten cells with one cluster and forty with a hundred, "every
  cell holds one cluster" is false, yet those ten per-cell `ρ`s are equally unidentifiable,
  and the number they report is the between-cell share relabelled.
- `estimand` is a population average and every cell holds exactly one cluster → this is the
  correct structure for that estimand, and the report MUST set
  `single_cluster_per_cell: true`. It is NOT a violation: the between-cell share *is* task
  heterogeneity, which is what a population average wants to see.
- A per-cell rate with `single_cluster_per_cell` declared → FAIL: the declaration contradicts
  the estimand, and one of the two is wrong.

**At Rung C, declare; do not infer.** The floor form releases only `k` and `N`, and
`k/m = 1` is a mean over cells, not a per-cell fact: `k = 16` across 16 cells can hide one
cell with two clusters and one cell with none. So a Rung C report that claims a per-cell
rate MUST declare `triple.single_cluster_per_cell` explicitly; without it the validator
returns *not satisfied* rather than assuming the comfortable answer. The weakest rung is
where this gate is most needed, not the place to waive it.

**Why it is first.** The same 594 episodes support several different correlations
depending on which unit is the trial and which is the cluster; a number reported without
its triple cannot be compared with any other number, including another number from the
same release.

**Rungs.** All four. This clause is the one that makes a C-level report worth reading.

---

## ERS-2 — Print the effective-size column (verified)

**Requirement.** Beside `N`, a report MUST print `J`, `k`, `ρ̂` with a 95% interval,
`deff`, and `n_eff`, with the standard error computed at the **cluster** level rather than
the operation level. `n_eff` MUST be derived as `N/deff`; a report MUST NOT print
`J/deff`, `k`, or a "trials per cell" figure in that column, and MUST NOT write
`n_eff ≤ k` (see ERS-0 §0.5 and `spec/rungs.md` §4).

**Fields.** `correlation.rho`, `correlation.rho_ci95`, `correlation.deff`,
`correlation.n_eff`, `correlation.se_basis = "cluster"`, `units.N`, `units.J`, `units.k`.

**Verification (verified).** The validator recomputes from the released per-cluster
counts (Rung A-) or per-trial rows (Rung A):

1. `p̂_i = s_i/n_i` per cluster; `p̄ = Σ n_i p̂_i / N`;
2. `MSW = Σ_i n_i p̂_i(1 − p̂_i)/(N − k)`, `MSB = Σ_i n_i (p̂_i − p̄)²/(k − 1)`;
3. `n₀ = (N − Σ n_i²/N)/(k − 1)`;
4. `ρ = (MSB − MSW)/(MSB + (n₀ − 1)MSW)`, `deff = 1 + (J − 1)ρ`, `n_eff = N/deff`.

`k ≥ 2` is required for any of this: with a single cluster, `MSB`, `n₀` and `ρ` are
undefined (they divide by `k − 1`), and the report falls to the floor form of Rung C —
`n_eff ∈ [1, N]`, flagged under ERS-8 — however many trials that one cluster contains.

Passing takes two independent checks, because "is the estimate right" and "is the
arithmetic right" are different questions:

1. **Agreement with the recomputation.** The reported `ρ` MUST be within `0.01` absolute
   of the value recomputed from the released counts or rows.
2. **Internal consistency, exactly.** `deff = 1 + (J − 1)·ρ_reported` and
   `n_eff = N/deff`, with `ρ` the report's own value and `J` the value in `units.J`, both
   exact to published rounding. A report is allowed to be slightly wrong about `ρ`; it is
   not allowed to be wrong about its own arithmetic.

Two tolerances that are not independent would be worse than one: at `ρ = 0.198`, `J = 8`,
a `ρ` at the edge of the 0.01 band moves `deff` by 2.9 %, so a 2 % relative band on `deff`
would reject a report that the `ρ` band accepted, and would reject it harder the smaller
`ρ` is. The interval is checked for self-consistency — ordered, non-empty, containing the
report's own `ρ`; containing the recomputed `ρ` as well is a warning, not a failure, since
a percentile interval from a finite bootstrap need not bracket a point estimate it was
built around.

A report whose `n_eff` equals `J/deff` fails on unit grounds even if every other number is
right — that is the error this clause exists to catch.

**What `deff` is exact for.** `deff` is the variance ratio for a **mean or a proportion** —
for the rate this clause is about — and for nothing else. It is not the design effect of a
distributional distance: a KS statistic, an MMD, an effective-rank difference have no `deff`
of this form, and `n_eff` is not their sample size. Nor is `n_eff` the size of one cluster:
it is the number of independent trials the reported rate is worth, which is why it may exceed
`k` and may not exceed `N`. ERS-13 computes its bounds at `n_eff` on the strength of this
paragraph, so the paragraph has to exist here rather than be assumed there.

**What passing this clause means.** That the reported chain is the chain of the counts the
report published, and that the reported `ρ` is within `0.01` of the one those counts imply. It
is not a statistical guarantee about `ρ̂`. A cluster-size distribution with one cluster holding
most of the trials, a cluster table that is honest and unrepresentative, a design effect that
is right for the wrong reason — all pass, because this clause checks the arithmetic a reader
can redo, not the design the arithmetic came from. Nothing here requires `N/k` to be roughly
constant; a report may say so and be more informative, and a report that says nothing about it
is still conforming. A verified check read as a proof is worse than an attested claim, and the
sentence exists to stop that reading.

**Averaging across strata.** When a figure pools strata, the report MUST state the pooling
rule. A variance ratio of summed mean squares
(`Σ(MSB − MSW)/Σ(MSB + (n − 1)MSW)`) and an average of stratum correlations are different
estimands; either is acceptable, but the report MUST name which it used, and SHOULD print
the other as a cross-check when it differs by more than 5%.

**Rungs.** A and A-: computed and verified. B: `ESS` from the published SE, verified
arithmetically. C: **floor form** — print `k` and the interval `[k, N]`, labelled as the
range `n_eff` is known to lie in, and print no point value.

---

## ERS-3 — Pre-register the scoring (attested)

**Requirement.** A report MUST attest that the metric, the threshold, the analysis plan,
and the exclusion and cohort rules were fixed before results were seen, and MUST publish
those rules with the release. The attestation MUST name a signer, a role, a date, and
evidence that cannot change after the fact: **MUST** carry `evidence_sha256`, the digest of
the bytes it points at, and **SHOULD** additionally use an immutable address (a DOI, a
commit-pinned URL, or a `ref=<sha>` link). The digest is the requirement; the address form
is a recommendation. A mutable URL whose bytes are hashed is stronger evidence than a
commit-pinned URL with nothing to compare against, so a report that supplies the digest is
never rejected for the shape of its link.

**Fields.** `attestations[]` entry with `clause = "ERS-3"`, `by`, `role`, `date`,
`evidence`, `evidence_sha256`; plus `preregistration.metric`, `.threshold`,
`.analysis_plan`, `.exclusions`, `.cohort_rule`.

**Verification (attested).** A pre-registration cannot be recovered from a results table,
so no computation is possible. The validator checks that an attestation exists, that its
date is not later than the release date, that the evidence link resolves to a document
(not to the release itself), that the digest is present and is a digest, and that the four
rule fields are non-empty. The reader
checks whether the evidence says what the attestation claims.

**What `attested` does not carry.** It does not carry the *direction of the date*. A registration
written before the first scored run and one written after the results were known produce the same
`attested` state: the validator sees a signer, a role, a date, a digest and a link in both cases,
and the field that would separate them — `registration_timing` — is inside a closed object, so a
report cannot carry it at all. What the state records is that a dated, signed, digest-bound record
exists and is not later than the release; what it leaves to the reader is whether that record
predates the run. Where the distinction matters, the reader reads the linked record, which is the
only place the direction is written down. Issue #8 holds the exhibit for this and asks for the field
at the next minor version; until then this paragraph is the whole of the claim, and a report is not
weaker for saying so.

**Why.** A cohort rule chosen after the fact can reorder a leaderboard without any number
being wrong; the discipline is procedural, and the standard says so rather than pretending
otherwise.

**Rungs.** All four. At C the cohort rule is still declarable even when nothing can be
recomputed.

---

## ERS-4 — Ship artifacts sufficient for third-party recomputation (verified)

**Requirement.** A report MUST publish the artifact set its declared rung needs, with a
schema and a schema version, so that a consumer can parse the release without reading a
paper.

| Declared rung | Minimum artifact set |
|---|---|
| A | per-trial outcomes; cluster identifier per trial; timestamps defining the clock |
| A- | per-cluster counts `(n_i, s_i)`; cluster identifier — one row per cluster, so `k` rows |
| B | per-cell rate, cluster-robust SE, `k`, `n` |
| C | `k`, and the trial count `N` — the two numbers the floor interval `[k, N]` is made of |

**Fields.** `artifacts.per_trial` (`path`, `schema`, `fields[]`), `artifacts.counts`
(`path`, `schema`), `artifacts.version`.

**Binding the claim to the evidence.** Each declared artifact carries a `sha256` digest,
and the validator recomputes it. A verified claim that is not bound to a file a third party
can hash is a claim about a file that may have been edited afterwards, and 0.9 refuses it
for the set the rung requires. (The digest does not prove the file is *the* release — only
the release's own publication can — but it does prove the numbers in the report were
computed from the bytes the report points at.)

**Verification (verified).** The validator checks that the declared files exist and parse,
that their digests match, that the declared schema version is known, that the row count
equals `N` at Rung A and `k` at Rung A- — a counts artifact with one row per *trial* would
be a per-trial artifact without a cluster column, and is rejected on that ground — and,
at Rung A, that `ρ`, `deff` and `n_eff` recomputed from the per-trial rows agree with the
reported values under ERS-2. A release that claims Rung A on a declared-but-absent
artifact set fails; a release that claims Rung A- on counts passes, because counts are
exactly what Rung A- needs.

**Rungs.** All four, with the set narrowing as above. This clause is why Rung A- exists:
most releases can ship counts long before they can ship rows.

---

## ERS-5 — Make the headline recomputable (attested)

**Requirement.** A report MUST pin the commit or tag of the code that produced the
headline, publish the seeds, publish the scripts, and state the tolerance within which the
headline reproduces. Uncertainty about reproduction MUST be stated, not smoothed.

**Fields.** `artifacts.headline_recompute.commit`, `.seeds[]`, `.scripts[]` (a path, or
`{path, sha256}`), `.tolerance_abs` or `.tolerance_rel`.

**Verification (attested).** The pins and the seed list can be checked for presence, and a
third party can re-run them; whether the run actually reproduces is an attestation until
someone does. Three things are checked rather than attested: `tolerance` is a number rather
than "approximately"; every entry in `scripts[]` resolves to a file, against the report bundle
first and the repository root second; and an entry that carries `sha256` matches it. A script
list naming files that do not exist is not a pin, it is a claim about a file that may never
have existed — the same defect ERS-4 closes for the data artifacts, and it is closed here for
the code that produced them.

**Rungs.** All four. A C-level release can still pin the commit that produced its counts.

---

## ERS-6 — Calibrate the null and print the table (attested)

**Requirement.** If a report states a significance claim or a detection rate, it MUST
publish empirical Type-I rates for every test used, on a same-model split, at the resolution
actually used, with the resolution stated. The permutation rule MUST be
`p = (1 + #)/(B + 1)` with `B ≥ 999`.

**Fields.** `type1[]` entries with `test`, `alpha`, `rate`, `successes` (MUST at A− and A,
MAY at B and C), `B`, `resolution_min`, `attainable_max`, `attainable_max_comparison`
(`"<"` or `"<="`), `replications`, `replications_basis` (`per-cell | per-policy | pooled`),
`rate_rounding_decimals`, `split = "same-model"`.

**Verification (attested).** A Type-I rate cannot be recomputed from a leaderboard. The
validator checks that the table exists, that `B ≥ 999`, that `resolution_min` **equals**
`1/(B+1)` — the grid's finest step is exactly one count out of `B + 1`, so a table claiming
a finer resolution is reporting a `p` its own grid cannot produce — that `attainable_max`
equals the largest grid value strictly below `alpha` (or at or below it, if the report
declares `"<="`) and is not `0`, that the rate is reconstructible from `replications` at the
declared rounding, and that every test named in `claims_tests[]` has a row.

**The rate check.** The rate is a count divided by `R`, printed to `d` decimals, so
`rate × R ∈ ℤ` is the wrong test: `67/1600 = 0.041875` prints `0.042` and `0.042·1600 =
67.2`. Two checks are admitted, and the printed count is the strong one:

- **with `successes`** (MUST at A− and A, MAY at B and C): `rate` MUST equal `s/R` rounded
  half-up to `d` decimals, compared in integer arithmetic — `(2·s·10^d + R) / 2R` — because
  `s/R` is generally not binary-representable and a float `round` decides the tie by parity,
  not by the rule. `17/400 = 0.0425` must print `0.043`; printing `0.042` fails. This is the
  check that catches a count carried across levels.
- **without a count**: the rate MUST lie within half a unit in the last place of some `c/R`,
  which is informative only when `R·10⁻ᵈ < 1`. At `R = 1600, d = 3` this form accepts
  every three-decimal rate, and the standard says so instead of claiming a check it does not
  have. That is why the count is mandatory at the top rungs: a benchmark could otherwise
  skip it and leave only the branch that checks nothing.

`replications` sits on three grids for a 400-split four-object table — `400` per cell,
`1600` per policy, `3200` pooled — so the level is declared (`replications_basis`) and the
arithmetic is a consistency check at that level, not a proof that the level is right. The attestation
carries the run.

**Why `attainable_max` and not just the rate.** A permutation test with `B` resamples
cannot emit a `p` below `1/(B+1)`; the largest value it can emit while staying under
`α = 0.05` is therefore `2/51 ≈ 0.039` at `B = 50` and `49/1000 = 0.049` at `B = 999`
(under a strict `"<"` rule; with `"<="` at `B = 999` it is `0.050`). That ceiling, not the
measured Type-I rate, is what bounds a nominal 5 % test; a table that prints only the rate
leaves a reader unable to tell a calibrated test from one whose grid cannot reach `α` at
all.

The ceiling is by construction `≤ α` — it is the largest grid point below `α` — so it is
never evidence *against* the test. Two things follow. First, an observed Type-I rate above
the ceiling is a **warning**, not a failure: it says the pooled-resample null is not exactly
exchangeable, which is a finding about the design, not a defect in the report. Second, the
case that IS a failure is the **empty** grid: when `α` sits below the finest attainable
value, `attainable_max = 0` and no `p` the test can emit is below `α`, so the test cannot
reject at its own level on any data. `B ≥ 999` guarantees a step of `0.001`; it guarantees
nothing about `α`, and `α = 0.001` at `B = 999` is exactly this case.

**What `vacuous` does not carry.** It does not carry that the clause is inapplicable to the
system, and it does not carry that the release claims nothing. The state records one thing: the
trigger field is absent from the report, so the clause was never entered. A report that omits
`claims_tests` and a report that makes no significance claim are the same JSON, and only the
validator's console line — `no significance is claimed (no claims_tests, no type1)` — tells a reader
which silence this is. A reader of the report alone cannot tell. Issue #7 proposes making the
negative a declaration rather than an omission and asks which classes of clause should bear one;
the answer is a decision this version does not take, and the criterion it would be taken on is
printed there rather than here.

**Rungs.** A, A-, B. At C the clause applies only if the release prints p-values; a
release that prints none is not asked to calibrate any.

---

## ERS-7 — State annotation provenance and run the sensitivity (attested)

**Requirement.** A report MUST state what fraction of trials carry manual review, the
disagreement rate between review and classifier, and the headline recomputed on each
subpopulation. Where cluster size can be an outcome rather than a design choice, the report
MUST test whether size predicts the outcome and MUST report the equal-weighted estimate
alongside the size-weighted one.

**Fields.** `annotation.manual_review_fraction`, `.disagreement_rate`,
`.subpopulation_headlines[]`, `.size_predicts_outcome`, `.equal_weighted`.
`annotation.equal_weighted` is required when `triple.clock.event` is interval-based
(cluster size is then an outcome).

**Verification (attested).** Provenance is a fact about a process. The validator checks
that all fields are present, that the subpopulation list is non-empty when more than one
subpopulation is declared, and that an equal-weighted estimate exists whenever the clock
makes cluster size an outcome. It cannot check the numbers; the evidence link is the check.

**What `vacuous` does not carry.** It does not carry that a human ever looked, and it does not
carry that none did. The state says only that `annotation` is absent, so provenance was not entered.
For a fully automated benchmark that is the ordinary case and the label is the most a reader can be
told; for a benchmark that did annotate and left the block out it is indistinguishable from the
first. Issue #7 calls this its hardest case and says why: in a fully automated pipeline annotation
quality is less a claim about analysis than a component that does not exist, which is exactly the
line between a required negative and scope creep.

**Rungs.** A, A-, B. At C the clause applies only when the reported rates are
classifier-derived; a release that reports only human-reviewed counts states that and
stops.

---

## ERS-8 — Handle the degenerate cells explicitly (verified)

**Requirement.** Constant-outcome cells (all successes, all failures), degenerate
baselines, and cells at the boundary MUST be flagged rather than silently dropped, and the
flagging rule MUST be printed.

**Fields.** `degenerate.rule`, `degenerate.flagged[]`, and a per-cell `flag` value in
`cells[]`.

**Fields (Rung C).** `degenerate.rule` and `degenerate.excluded` — the rule, and a
declaration of whether any cell was excluded under it. A Rung C release has `k` and `N`
and no per-cell values, so it cannot count degenerate cells; the standard does not ask it
to invent a number it does not have. `degenerate.count` is MAY at C, required nowhere else.

**Verification (verified).** The validator checks that every cell whose outcome is
constant carries a flag, that every flagged cell still appears in `cells[]` (a dropped
cell is a silent exclusion), and that the number of reported cells equals the declared
cell count. At Rung C it checks that the rule is printed and the exclusion declaration is
present and consistent with `units.declared_cells` where that is declared.

**Rungs.** All four.

---

## ERS-9 — Report the rung, name the estimator, never spend the floor (verified)

**Requirement.** A report MUST declare its rung (A, A-, B, or C), name its estimator, and
carry the artifacts that rung requires. A report at Rung C MUST NOT present a budget,
sample-size recommendation or precision claim derived from the certified floor.

**Fields.** `rung.claimed`, `rung.estimator`, `budget` (object or null), and inside it
`budget.basis` — an enumerated token, not free text: `floor_k`, `rho_hi`, or
`borrowed_rho`. A budget whose basis is `rho_hi` or `borrowed_rho` MUST also carry
`budget.rho_hi` (the envelope value) and `budget.rho_source` (a URL or DOI). `borrowed_rho`
is the only legal channel in this standard for a number measured on another benchmark, and
a loan carries the same discipline as a reported number: it MUST also carry
`rho_source_triple` (the lender's `trial_unit`, `cluster_unit` and `estimand`) and
`rho_comparability`, one sentence saying why the lender's nesting, clock and estimand make
the loan legitimate. A borrowed `ρ` without its triple is the 1.7 error with a citation
attached.

**Verification (verified).** The validator checks the rung against the artifact set
(ERS-4) and against the reported outputs: Rung A requires per-trial rows and timestamps;
A- requires per-cluster counts; B requires a cluster-robust SE and `k`; C requires `k`
**and** `N` — the floor interval `[k, N]` that ERS-2 prints at C is not printable from `k`
alone. It then applies the floor rule on the enumerated basis: `basis = floor_k` with any
non-null budget fails, at C and everywhere else, because a budget built on a number that
cannot fail cannot be checked; `rho_hi` and `borrowed_rho` pass only with the envelope and
its source printed and `rho_hi ≥ ρ` (equality is allowed and flagged, since on a degenerate
cell a bootstrap upper bound can sit exactly on the point estimate), and, for
`borrowed_rho`, the lender's triple and a comparability statement. Free text is not accepted here for the reason the clause is verified
at all: a rule that a phrase can evade is a declared rule wearing a verified badge.

**Why it is verified rather than declared.** The rung claim is testable against the
artifacts, and the floor rule is a statement about the document, not about the world. Both
are mechanical, so both are checked mechanically.

**Rungs.** All four, since declaring the rung is the clause that defines the rung.

---

## ERS-10 — Version the standard and open it to comment (declared)

**Requirement.** Each release of this standard carries a version; each reported result
cites the version it followed; every change to the standard is public and reviewable, with
the rationale recorded in `CHANGELOG.md` and the discussion kept in the issue tracker.

**Fields.** `ers_version`, `standard_version_cited`, `report.release.id`.

**Verification (declared).** The validator checks that both version fields are present and
that `standard_version_cited` is a version string it recognises. Nothing else is
mechanical: the clause is a commitment about process, and its check is that the commitment
is on the record.

**Numbering.** Clauses are numbered `ERS-1 … ERS-13` from the 0.10 series and are never
renumbered. A new requirement takes the next free number; a retired one keeps its number
and moves to `spec/retired/` with a pointer. Cross-references in papers, issues and pull
requests therefore remain valid forever, which is the point of numbering anything.

**Version numbers.** Each release states its class — patch, minor, or later major — on the
line of `CHANGELOG.md` that names the clauses it touches, and the class is the one ERS-0 §0.8
defines by what a release does to the acceptance set: a patch leaves it unchanged and proves
that by replay, a minor changes it and prints the impacted objects with a witness for each. The
distinction is measured, not editorial — `tools/acceptance_delta.py` computes it against a
named base revision — and a release whose measured delta contradicts its stated class does not
ship.

Major is the one class the measurement does not decide, and the exception is stated here so that
the test above cannot be read as covering it: ERS-0 §0.8 reserves major for 1.0 and for retiring a
clause, so a major release is one whose number the series reserved, and the delta it ships is
reported beside the number rather than used to derive it. 1.0.0 is that case — major by
reservation, carrying the acceptance delta of 0.11.0 because that work landed after the 0.11.0
tag.

**Statements about other clauses.** A sentence saying what another clause requires MUST be
written in that clause. Where a cross-reference cannot be avoided it names the clause ID and
stops; it does not paraphrase the content, because a paraphrase cannot be resolved, and a
reader has no way to tell a faithful one from an invented one. `tools/ref_lint.py` resolves
every clause, rule and section ID in this tree and fails on a dangling one — it cannot see a
paraphrase, which is precisely why the previous sentence forbids writing one.

**Rungs.** All four.

---

## ERS-11 — Calibrate the judge before you trust the number (verified)

**Requirement.** If any outcome, rate or cell verdict in the report is produced by an automated
judge — a model, a classifier, or a script that maps artifacts to a verdict — the report MUST
publish a calibration table for each such judge: the reference it was measured against, the
labelled cases as a bound artifact, the 2×2 confusion counts, chance-corrected agreement `κ`
— **Cohen's `κ`**, the one variant four counts determine — with a 95 % interval **and that
interval's width**, raw agreement, and the two one-sided error rates. The reference MUST be human: either a person labelled each case, or a person adjudicated
model-produced labels, in which case the adjudication protocol MUST be printed. A judge whose
reference is missing, or is another model's output with nobody over it, MUST NOT carry a
headline. Where the calibration set was labelled by more than one person, human–human `κ` MUST
be printed: it is the ceiling the judge is read against, not a formality.

**Fields.** `judges[]` with `scope`, `implementation` (name, version, hash), `reference`
(`human` or `human_adjudicated`), `adjudication_protocol` (required for the latter),
`reference_artifact` (`path`, `sha256`), `n`, `confusion` (`tp`, `fp`, `tn`, `fn`), `kappa`,
`kappa_ci95`, `kappa_ci95_width`, `raw_agreement`, `false_pass_rate`, `false_fail_rate`,
`human_human_kappa`, `recalibrated_for[]`.

**Verification (verified).** The counts come from the artifact, not from the report: the
reference artifact is a CSV with one row per labelled case and two 0/1 columns, `human` and
`judge`, and the validator recomputes the 2×2 from those bytes. A table that disagrees with its
own labels fails, because a summary of labels is not a claim beside them. Everything else is a
function of the four counts and is recomputed: `n = tp+fp+tn+fn`; raw agreement `(tp+tn)/n`;
`κ` from the two margins; the interval must bracket `κ`, and the printed width must equal
`upper − lower`. A table with any empty cell fails: with a zero margin the interval is not
estimable and `κ` is undefined at one end. The recomputations are compared within `0.001` — the
tolerance is printed here because it decides acceptance, and because a report should not have to
discover a threshold by failing it. A judge that clears all of this but names a non-human
reference fails on `R-11.2`. Human–human `κ` is required; a judge scoring above the human
ceiling is a **warning**, not a failure — when a judge beats its own label set, the labels are
what needs re-reading.

**What `verified` does not carry.** It does not carry that `κ` was computed, and it does not
carry that the precondition behind the calibration still holds. `verified` here means one thing: `κ`
was recomputed from the reference artifact, on the bytes, where those bytes exist and resolve. When
the original items no longer exist, the two annotations cannot be redone, `human_human_kappa` is not
merely unreported but uncomputable — and the report has no field in which to say so, because the
calibration record is closed. The absence then reads as `not satisfied`, which is the same signal as
"not tested" and as "tested and the number is missing". Those are three different facts and the
verdict distinguishes none of them. Until a `kappa_status` field exists (issue #9), a release in
that position should state the reason in the free text of its ERS-11 attestation: the attestation
changes no verdict, and no reader should mistake it for one.

**What the width check absorbs, and what it does not.** `R-11.7c` lets the printed width
differ from `upper − lower` by `0.002`, which is the room that reparsing two printed numbers
needs and nothing more. Rounding is a larger error than that: two-decimal rounding moves each
endpoint by at most `0.005`, so a width rounded from unrounded endpoints can differ by up to
`0.005`, and this section's own example at `n = 350` does — `0.097942` prints as `0.10`, a
difference of `0.002058`. The interval and its width are therefore printed at the same
precision: with both at two decimals the difference is a number those two decimals can express,
and only parsing noise remains; four-decimal endpoints beside a two-decimal width fail
`R-11.7c`, correctly, because the two would then describe different intervals. The 0.10.2 text
said the opposite — †"within 0.002, so a width printed to two decimals passes" — and its own
fixture refutes it; that is defect D5, and the repair is this paragraph, not the tolerance.
Widening the tolerance would change which reports pass, which is a minor version and not an
edit.

**Why the width is printed, and why no `κ ≥ 0.6` threshold.** `κ` without its interval is a
number whose precision the reader cannot see. The interval this paragraph has in mind is the
large-sample normal interval at fixed margins: with `p_o` the raw agreement and `p_e` the chance
agreement the two margins imply,

> `SE(κ) ≈ √[ p_o (1 − p_o) / (n (1 − p_e)²) ]`, 95 % interval `κ ± 1.96·SE`,

printed to two decimals, half-up, the rule ERS-6 states for `rate`. At `n = 350` with this
section's fixture (`p_o = 0.943`, `p_e = 0.504`) that is `0.10` wide and decides something; at
`n = 30` it is `0.33` wide and decides nothing. The two numbers come from that one expression so
that a reader holding `(p_o, p_e, n)` can reproduce them; a figure whose method is not printed
is a figure nobody can check, which is the failure this paragraph had until 0.11, when it
printed `0.07` for the first of them and contradicted its own example. The clause does not
*require* this interval: `R-11.7` asks that the printed interval bracket `κ` and `R-11.7c` that
its printed width equal `upper − lower`, whatever method the report used, so a bootstrap
interval conforms. What is required is that a width is printed and belongs to the interval it
is printed beside; the normal approximation is the illustration, and it is labelled as one.
Printing the width is the same move as printing `attainable_max` in ERS-6 — the report shows
the resolution it actually has, instead of being held to a threshold that a large enough `n`
would buy. A fixed
acceptance line (`κ ≥ 0.6`, `≥ 0.8`) would be a target to optimise rather than a description of
the calibration, and it would move the argument from "is this judge's agreement measurable" to
"is this judge's `κ` above the line", which the line cannot answer.

**Why the two error rates and not one number.** `κ` is symmetric and says nothing about direction,
and direction is the whole risk. A judge that passes what a human fails inflates every rate in the
report; one that fails what a human passes deflates them. Two judges can share a `κ` and sit on
opposite sides of that trade, so the report prints both.

**Why human adjudication is allowed.** The common and legitimate arrangement is a model labelling
at scale with people adjudicating a sample or a contested subset. Forbidding it would forbid the
only affordable way most releases will ever be scored, and would push the practice out of the
calibration table rather than into it. What the clause requires is that the arrangement is
described: who adjudicated, on what basis, with what disagreement rule — because "human-checked"
covers everything from a second full pass to a skim of the disagreements.

**Why now.** The cost of automated scoring has fallen faster than its validation has. A frontier
model in this class reads video natively, costs a few dollars a task, and posts a 64 % hallucination
rate on an open factuality benchmark — cheap enough that reaching for one is the default, wrong
often enough that the calibration table is the only thing standing between a report and its
scorer's optimism. This clause does not forbid an automated judge. It prices one.

**What `verified` does not carry, on ERS-12.** It does not carry that the planner's internals were
observable. `verified` means the validator recomputed `K × I` from a published artifact; for a
closed-source API planner that returns an action and nothing else, the artifact does not exist and
`K × I` is not unreported but unobservable — the count is outside the API boundary, and no
instrumentation of the caller recovers it. The closed `planner.search` object then has no field in
which to say so, and a missing field is read as a clause failure. The distinction an auditor needs
most is "the budget is known and withheld" versus "the budget cannot be observed"; `verified`
answers neither, and this clause should not be read as if it did. Until an `instrumentation:
full | partial | black_box` declaration exists (issue #11), a release in that position should state
it in the free text of its ERS-12 attestation, and a reader should not read the absence of a
recomputed `K × I` as a finding about the planner's cost.

**Rungs.** All four, conditional: it applies when the release reports an automated judge, and is
silent when every verdict is human.

---

## ERS-12 — Name the planner and print its budget (verified)

**Requirement.** A report whose success rate depends on planning with a learned world model MUST
declare the planner interface (`search`, `direct`, or `guarded`), the search budget as candidate
sequences per decision (`K × I`), whether the planner is adaptive or early-stopping, the plan
horizon, the replan rule, and the hardware behind any latency it prints. Success MUST be reported
per interface. The headline MUST name the mode it comes from. A speed-up MUST print both numbers
it divides **and say which one it used** — the declared budget or the measured usage.

**Fields.** `planner.interface`, `.search.candidates`, `.search.iterations`,
`.search.queries_per_decision`, `.search.adaptive`, `.search.queries_actual`,
`.search.horizon_steps`, `.search.replan`, `.latency_ms`, `.hardware`, `.modes[]` (`interface`,
`success_rate`), `.headline_mode`, `.budget_ratio` (`baseline_queries`, `ratio`, `basis`).

**Verification (verified).** `queries_per_decision` MUST equal `candidates × iterations` in integer
arithmetic: a budget that does not multiply is not a budget, it is a phrase. `queries_actual` is
the candidate sequences actually scored per decision: an adaptive planner MUST print it, and a
fixed planner MUST print it equal to the budget, because a fixed planner spends what it declares.
Actual above budget fails — one of the two is not the run. `direct` with a non-zero candidate count
fails; `search` or `guarded` with zero fails. `budget_ratio` MUST name its `basis` (`budget` or
`actual`) and the ratio is recomputed from that number and the baseline; a ratio that does not say
which of the two it divides is not a ratio, and a "300×" computed on a budget the planner never
spends is an overstatement with a decimal point. Every interface the release prints has its own
row, the interfaces are distinct, and `headline_mode` names one of them. A latency without hardware
fails — a millisecond is a property of a machine.

**Why the budget is not the usage.** The published planners are increasingly adaptive: they stop
when a candidate clears a threshold, or allocate per decision. For those, `K × I` is a ceiling,
and a ratio computed on the ceiling credits the planner with work it did not do. The two numbers
are cheap to print and they answer different questions — "what did it cost at worst" and "what did
it cost" — and the second is the one an efficiency claim is about.

**Why.** The planner is not a detail of the evaluation; in the published record it is often the
larger part of it. Over 1,188 episodes across nine model–benchmark settings, at least 55 % of the
reported failures were search errors — failures a different planner with the same model and budget
avoids — and replacing the planner cut failures from 135 to 61 without touching a weight. In the
other direction, on Push-T, 2,400 scored sequences and 9,000 reach the same 96 %: the same model,
two budgets, one number. A success rate printed without `K` and `I` is therefore a statement about
a planner and a model, attributed to the model.

**Rungs.** All four, conditional: it applies when a reported rate depends on planning, and is
silent for policies that emit actions directly.

---

## ERS-13 — Report seed dispersion and declare the floor (verified)

**Requirement.** A headline that comes from stochastic training runs MUST report the number of
seeds and every per-seed value, and the headline MUST be the declared aggregate of them. It MUST
also declare the ledger the seeds came from: how many runs were started, how many were reported,
what was excluded and why, and by which rule the reported run was chosen. A cell whose one-sided
95 % lower bound on its success rate reaches 0.95 MUST set `at_floor: true`, and the release MUST
NOT cite that cell alone as evidence of improvement. A cell with no successes MUST print its
one-sided upper bound, and a cell with no failures MUST print its lower bound: a count of zero is
a bound, not a zero. A comparison the release draws between two arms MUST be backed by a test or
by a difference interval, and MUST NOT rest on the overlap of the two arms' own intervals. A
diagnostic that classifies runs — collapse, divergence, a norm threshold — MUST print its
threshold and one category per seed.

**Fields.** `stability.seeds`, `.per_seed[]`, `.headline`, `.aggregation` (`mean` or `median`),
`.training` (`runs_started`, `runs_reported`, `exclusions[]`, `selection_rule`, and for
`best_of_k` the `k` and `selected_rank`), `.comparisons[]` (`a`, `b`, `method`, and `p` or
`difference_ci`), `.diagnostic` (`name`, `threshold`, `per_seed[]`), and per cell `at_floor`,
`upper95`, `lower95`, `attainable_max`, `floor_unreachable` beside the cell's `n`, which is
read through the `n_eff` ERS-2 requires.

**Verification (verified).** Three seeds minimum: two runs describe a range, not a distribution.
`per_seed` MUST carry one value per seed, and the headline MUST equal the declared aggregate to
0.005 — a headline that is not the mean of its own runs is a different experiment. The ledger is
an identity, not a courtesy: `runs_started = runs_reported + Σ exclusions`, and `runs_reported`
must equal the length of `per_seed`. A ledger that does not add up is a run dropped after the
fact with the arithmetic left to the reader.

The floor mark is computed, not declared: the one-sided 95 % lower bound is a closed form on the
cell's size, and a cell at or above the floor without the mark fails. A mark below the floor is a
warning. The mark MUST travel with the **effective** size, because the trigger point moves with it:

| effective trials | successes needed | exact lower bound there |
|---|---|---|
| 59 | 59 (100 %) | 0.9505 |
| 100 | 99 (99.0 %) | 0.9534 |
| 240 | 234 (97.5 %) | 0.9513 |
| 600 | 580 (96.7 %) | 0.9519 |
| 2 000 | 1 917 (95.85 %) | 0.9504 |

**The size is the effective size, not the operation count.** ERS-2 exists because a cell's trials
are not independent: they are grouped into episodes, and the between-episode variance is what
`deff` measures. So every bound in this clause — `upper95`, `lower95`, `attainable_max` and the
floor mark — is computed at the cell's effective size `n_bound`, with the count scaled alongside it,
`x_bound = k · n_bound / N`. Scaling the size alone would compare a count in operations to a size
in effective trials; scaling both keeps the rate and widens the interval to what the evidence
licenses.

`n_bound` is ERS-2's column, never a new statistic, and it is resolved in this order:

1. the cell's `n_eff`;
2. `N / deff`, the cell's own design effect;
3. **the floor form — the cell's own cluster count `k`.** ERS-2 falls to `[k, N]` in three cases
   and they are one branch, not three: a constant outcome (`rho` is not estimable from identical
   trials), `k < 2` (`MSB` and `MSW` divide by `k - 1`), and Rung C, which prints `[k, N]` and no
   point value. In all three, `k` is the only size the standard has, and it is the size this clause
   computes at — 30 episodes read at 30, not at a pooled 84;
4. nothing. There is no endpoint at `N`, and none at a pooled report-level `deff`. `k` is required
   at every rung (ERS-4), so a cell that reaches this line is missing the cluster count itself: an
   ERS-4 violation and an incomplete report (R-13.23), not a licence to assume independence. The
   least evidence is the last place to print the tightest bound, and a pooled `deff` is not this
   cell's design effect.

Because the floor form supplies `k` at Rung C, `at_floor` stays decidable there: the mark is
required or refused on a size the rung already prints, not on one it does not collect. The clause
therefore asks for `at_floor` on exactly those cells whose effective size is available, which at C
is every cell.

**The scaled count is rounded down.** `x_bound` is an integer count and `k · n_bound / N` need not
be one: 234 of 240 operations at `deff = 2.4` are 97.5 effective successes out of 100. A lower
bound increases with the count, so the count is floored and never rounded up — the conversion from
operations to effective trials may lower a bound and may not raise one. 234/240 at `deff = 2.4` is
therefore read as 97 of 100, lower bound 0.924, and the cell is **not** at the floor; 238/240 in the
same cell is read as 99 of 100, lower bound 0.953, and it is. Rounding to nearest would let half a
success buy the mark.

**Exact, and where that word stops.** The bound is the Clopper–Pearson limit inverted at
`(x_bound, n_bound)`, which is exact for independent Bernoulli trials. Under clustering it is not:
`n_bound = N/deff` is a variance-matched approximation, and the coverage of a bound computed there
is not controlled at 95 % in finite samples. ERS-2 says what `deff` is exact for, in one sentence —
"`deff` is the variance ratio for a **mean or a proportion** — for the rate this clause is about —
and for nothing else" — and this clause inherits that restriction rather than restating it. What
this clause needs is that the
bound be computed at the size the report itself claims, in one family, so that the printed number
and the mark cannot disagree. It does not need, and does not claim, exact coverage under dependence.

The difference is not cosmetic. 240 operations inside 30 episodes that all succeeded are 30
independent units, so their lower bound is `0.05^(1/30) = 0.905`, not `0.05^(1/240) = 0.988`: the
first says the rate is above 90 %, the second claims above 98.7 % from thirty episodes, and the gap
between them is 8.3 points of unjustified confidence. The same cell read at `deff = 2.4`
(100 effective trials) gives 0.971 — 6.6 points above the cluster reading, 1.7 below the operation
count, which is the range ERS-2's column buys and the reason it prints it.

**A bound printed at the wrong size fails, and the size that counts is the one the evidence
supports.** Not "any bound equal to the operation-count value": a report whose trials are
independent (`deff = 1`, `n_eff = N`) prints exactly the operation-count bound, and that is correct
for it. What fails is a bound computed at a size the report's own `n_eff`, `deff` or cluster table
does not support — a 0/240 cell printed as `0.0124` when its 30 episodes license `0.0950`, or a
`234/240` mark computed at 240 trials. The failure names both numbers, so the reader can see which
size the report used. A cell whose `n_eff` is not `N/deff` on the report's own numbers also fails:
the size a bound is computed at is ERS-2's column, not a value chosen for the bound.

**The floor is unreachable below 59 effective trials, and the report must say so.** Solving
`0.05^(1/m) >= 0.95` gives `m >= ln 0.05 / ln 0.95 = 58.4`, and that end is exact at every size, so
the number itself does not move — what moves is the size it is read at. 240 operations at
`deff = 2.4` are 100 effective trials: the floor is reachable, and the cell needs 99 % to claim it.
The same 240 operations at `deff = 8` are 30: the floor is out of reach at any outcome, and the
report MUST print `attainable_max = 0.905` or set `floor_unreachable`, because 0.905 is its
ceiling. Without that, an absent mark reads as a low level when it is only a small sample. This is
the same move as ERS-6's `attainable_max`: print the ceiling, so the reader is not asked to guess
which of the two a blank means.

**Overlap is not absence of difference.** Two arms' intervals can overlap while a test on the same
two arms is significant, and the case is not exotic: 0 of 10 against 5 of 10 gives exact intervals
[0, 0.308] and [0.187, 0.813], which overlap, and a one-sided exact test at p = 0.016. Both
statements are true because the marginal intervals answer a different question from the
comparison. A `comparisons[]` entry whose method is interval overlap therefore fails: it is not
weak evidence, it is the wrong inference. Report a test, or the difference's own interval —
[0.117, 0.763] for that pair, which excludes zero.

**What the floor means, and what it does not.** A one-sided lower bound at 0.95 says the interval
excludes every rate below 95 %: the cell is *confident at* the floor. It does not say the cell can
no longer separate two models. That is a property of the pair being compared, not of the level, and
this series has measured it: on far pairs a cell of 20 is saturated, on near pairs 60 is still
under 0.80. A single-arm level mark cannot establish "does not discriminate", so the clause does
not claim it — it marks the level, requires the `n` that makes the mark readable, and says (SHOULD)
that any comparison drawn inside a marked cell reports the difference's interval rather than the
two rates.

**Why seeds are a clause and not a courtesy.** The stability claims this series has to read are
counts over seeds: a collapse rate reported as 50 % → 0 % is five of ten runs becoming none of ten,
and "none of ten" is not "never" — its one-sided exact test gives p = 0.016, which is a real
effect, while its one-sided 95 % upper bound is 26 %, which is what ten seeds can actually
license. Both numbers are needed: the test says the change is unlikely under no effect, the bound
says how much room is left. Reporting only the first is how "0 %" comes to be read as "never". The
same clause catches the opposite: a per-seed list that does not average to the headline, which is
the signature of a run dropped after the fact — and the ledger makes that signature arithmetic
instead of inference.

**Why the scoring rule is a field.** A headline can be a pass@1 or the best of k attempts, and the
two differ by ten points on the same model and the same benchmark — 90.0 % pass@1 against 100 %
credit where any of five attempts suffices, as one 2026 system card reports of itself, adding that
full credit does not mean every attempt succeeded. Neither rule is dishonest; leaving the rule
unstated is, because the reader cannot tell which number they are reading. `selection_rule` is
therefore disclosed and not judged: best-of-k is a legitimate way to score, and a clause that
forbade it would get silence instead of a label.

**What `declared` does not carry, on ERS-13.** It does not carry that the seeds could have been
sampled. The stability block presupposes an engineering fact: that weights can be resampled from the
same training configuration under different seeds. That holds for a model this project trained and
not for a frozen third-party checkpoint, a closed API whose training is not the report's, or a
release whose training configuration is unpublished — for those, seed dispersion is not missing, it
is unavailable in principle, and the schema's closed seed block leaves nowhere to say so. `declared`
then reads as "the release did not bother", which is the wrong finding. Until a
`seed_status: retrained | frozen_pretrained | unavailable` declaration exists (issue #10), a release
holding a frozen checkpoint should say so in the free text of its ERS-13 attestation, and its point
estimate should be read as a point estimate, not as a stability claim that failed.

**Rungs.** All four, conditional: it applies when a release reports seeds or a run diagnostic, and
is silent for a single-run evaluation that makes no stability claim.

---

## What compliance does not mean

A compliant report is not a good benchmark, and an A-level report is not a better
benchmark than a C-level one — it is a more auditable one. The standard audits
reporting, not robots. Nothing here certifies safety, capability or reproducibility, and
no clause obliges a reader to accept a number: a clause obliges a report to make its
numbers checkable, which is a weaker and more useful promise.

## Versioning of this document

The 0.x series was a draft published for comment. It became 1.0.0 on 2026-12-25 on the
condition §0.9 derives from claims on the record — branch B, a substantive public review that
was dispositioned — and `STATUS.md` carries the derivation and the signed election rather than
a verdict typed by hand. While the series was draft, clause text was amended in place, each
amendment recorded against the clause ID; from 1.0.0 the clause text is frozen, and a change
requires a new clause number or a documented erratum. Every change, in either era, is listed
in `CHANGELOG.md`.

Each release states whether it is a patch or a minor version, by the test in ERS-0 §0.8: a
patch leaves the acceptance set unchanged and proves it by replaying the corpus and the closure
probes under both validators; a minor changes the acceptance set and prints the list of objects
it changed, with a witness for each. The measured delta is produced by
`tools/acceptance_delta.py` and published as `spec/closure-impact.md`; a release whose stated
class contradicts its measured delta does not ship.
