# EEO-ERS — Reporting Standard for Real-Robot VLA Benchmarks

**Version** 0.9.0-draft · **Status** draft for public comment · **Normative**

**Editor** Embodied Evaluation Observatory · **Supersedes** the draft clauses in
Appendix A of the EEO technical report, revision 7.2 (that appendix is now the informative
rationale, not the normative text).

This document is the standard. It is written to be read and applied without the paper:
each clause states one requirement, the artifacts that satisfy it, how a third party
checks it, and the rungs at which it applies. Where a clause needs a formula, the formula
is here or in Annex A. Where it needs a definition, the definition is in ERS-0.

## Status of this document

**Normative parts.** The normative parts of this specification are ERS-0 (*Terms*), ERS-1
through ERS-10 (*clauses*), the compliance ladder (`spec/rungs.md`), and Annex A
(*Estimators*). Everything else — this preamble's examples, `rationale.md`, `registry.md`,
the worked fixtures in `tests/golden/`, and the technical report the standard grew out of —
is **informative**. An informative part cannot create an obligation, and where an
informative part and a normative one differ, the normative one governs.

The key words MUST, MUST NOT, SHOULD, and MAY are to be interpreted as described in
RFC 2119 and RFC 8174.

**Conformance target.** The conformance target of this specification is a **published
benchmark report** — the document and artifact set a benchmark releases alongside its
numbers. A report conforms at Rung A, A-, B, or C when it satisfies, at that rung, every
MUST of ERS-1 through ERS-10 that applies there, each in the verification state its clause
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

The generated matrix with cell-by-cell notes is `spec/matrix.md`; it is produced from
`schema/clauses.json` so the two cannot drift.

---

## ERS-1 — Declare the triple before the number (declared)

**Requirement.** Every reported rate MUST state its trial unit, its cluster unit, its
cell, its estimand (per-cell rate or population average; participant-average or
cluster-average when they differ), its clock `τ`, and its booking rule (censoring or
ghost). MUST NOT print a rate whose triple is only recoverable from the code. When the
cell is the cluster, the report MUST say so (`single_cluster_per_cell`) and MUST NOT
present a between-cell share as a per-cell design effect.

**Fields.** `triple.trial_unit`, `triple.cluster_unit`, `triple.cell`, `triple.estimand`,
`triple.estimand_form`, `triple.clock.tau_s`, `triple.clock.event`,
`triple.booking.failure`, `triple.booking.censoring`, `triple.single_cluster_per_cell`.

**Verification (declared).** The validator checks that all nine triple fields are present,
and that the estimand names one of the two forms whenever cluster size can be informative
— that is, whenever the released cluster table shows clusters of unequal size. It cannot
check that the declaration is *true*; it can check that it is *complete*, which is what
stops a rate from being about nothing in particular.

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

**Fields.** `artifacts.headline_recompute.commit`, `.seeds[]`, `.scripts[]`,
`.tolerance_abs` or `.tolerance_rel`.

**Verification (attested).** The pins and the seed list can be checked for presence, and a
third party can re-run them; whether the run actually reproduces is an attestation until
someone does. The validator checks presence and shape, and that `tolerance` is a number
rather than "approximately".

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

**Numbering.** Clauses are numbered `ERS-1 … ERS-10` in the 0.9 series and are never
renumbered. A new requirement takes the next free number; a retired one keeps its number
and moves to `spec/retired/` with a pointer. Cross-references in papers, issues and pull
requests therefore remain valid forever, which is the point of numbering anything.

**Rungs.** All four.

---

## What compliance does not mean

A compliant report is not a good benchmark, and an A-level report is not a better
benchmark than a C-level one — it is a more auditable one. The standard audits
reporting, not robots. Nothing here certifies safety, capability or reproducibility, and
no clause obliges a reader to accept a number: a clause obliges a report to make its
numbers checkable, which is a weaker and more useful promise.

## Versioning of this document

The 0.9 series is a draft published for comment. It becomes 1.0 when at least one external
organisation has adopted a clause in a public release, or when the draft has drawn a
substantive public review; before then, the README and the release tag both say `draft`.
Changes inside 0.9 are listed in `CHANGELOG.md`; clause text is amended in place only
while the series is draft, and only with the amendment recorded against the clause ID.
