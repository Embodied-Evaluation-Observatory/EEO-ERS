# EEO-ERS — Reporting Standard for Real-Robot VLA Benchmarks

**Version** 0.9.0-draft · **Status** draft for public comment · **Normative**

**Editor** Embodied Evaluation Observatory · **Supersedes** the draft clauses in
Appendix A of the EEO technical report, revision 7.2 (that appendix is now the informative
rationale, not the normative text).

This document is the standard. It is written to be read and applied without the paper:
each clause states one requirement, the artifacts that satisfy it, how a third party
checks it, and the rungs at which it applies. Where a clause needs a formula, the formula
is here or in Annex A. Where it needs a definition, the definition is in ERS-0.

Conformance language follows RFC 2119: **MUST**, **MUST NOT**, **SHOULD**, **MAY**.
A report is *compliant* when every MUST at its declared rung is met, and it is *conformant
with a clause* only when the clause's own verification state is satisfied (ERS-0 §0.3).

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
ghost). MUST NOT print a rate whose triple is only recoverable from the code.

**Fields.** `triple.trial_unit`, `triple.cluster_unit`, `triple.cell`, `triple.estimand`,
`triple.estimand_form`, `triple.clock.tau_s`, `triple.clock.event`,
`triple.booking.failure`, `triple.booking.censoring`.

**Verification (declared).** The validator checks that all nine fields are present and
that the estimand names one of the two forms when the trial and cluster units differ.
It cannot check that the declaration is *true*; it can check that it is *complete*, which
is what stops a rate from being about nothing in particular.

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

It passes when the reported `ρ` is within 0.01 absolute of the recomputed value, `deff`
and `n_eff` within 2% relative, `n_eff = N/deff` holds to rounding, and the reported
interval contains the recomputed `ρ`. A report whose `n_eff` equals `J/deff` fails on unit
grounds even if every other number is right — that is the error this clause exists to
catch.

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
those rules with the release. The attestation MUST name a signer, a role, a date, and a
dated evidence link.

**Fields.** `attestations[]` entry with `clause = "ERS-3"`, `by`, `role`, `date`,
`evidence`; plus `preregistration.metric`, `.threshold`, `.analysis_plan`,
`.exclusions`, `.cohort_rule`.

**Verification (attested).** A pre-registration cannot be recovered from a results table,
so no computation is possible. The validator checks that an attestation exists, that its
date is not later than the release date, that the evidence link resolves to a document
(not to the release itself), and that the four rule fields are non-empty. The reader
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
| A- | per-cluster counts `(n_i, s_i)`; cluster identifier |
| B | per-cell rate, cluster-robust SE, `k`, `n` |
| C | `k`, and the trial count `N` |

**Fields.** `artifacts.per_trial` (`path`, `schema`, `fields[]`), `artifacts.counts`
(`path`, `schema`), `artifacts.version`.

**Verification (verified).** The validator checks that the declared files exist and parse,
that the declared schema version is known, that the row count equals `N`, and — at Rung A
— that `ρ`, `deff` and `n_eff` recomputed from the per-trial rows agree with the reported
values under ERS-2's tolerances. A release that claims Rung A on a declared-but-absent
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

**Fields.** `type1[]` entries with `test`, `alpha`, `rate`, `B`, `resolution_min`,
`split = "same-model"`.

**Verification (attested).** A Type-I rate cannot be recomputed from a leaderboard. The
validator checks that the table exists, that `B ≥ 999`, that `resolution_min` is not larger
than `1/(B+1)` (a `p`-grid cannot report a smaller rate than its resolution allows), and
that every test named in `claims_tests[]` has a row. The attestation carries the run.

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

**Verification (verified).** The validator checks that every cell whose outcome is
constant carries a flag, that every flagged cell still appears in `cells[]` (a dropped
cell is a silent exclusion), and that the number of reported cells equals the declared
cell count. At Rung C, where per-cell values may be absent, the report MUST at least print
the count of degenerate cells and the rule.

**Rungs.** All four.

---

## ERS-9 — Report the rung, name the estimator, never spend the floor (verified)

**Requirement.** A report MUST declare its rung (A, A-, B, or C), name its estimator, and
carry the artifacts that rung requires. A report at Rung C MUST NOT present a budget,
sample-size recommendation or precision claim derived from the certified floor.

**Fields.** `rung.claimed`, `rung.estimator`, `rung.evidence_ok`,
`budget` (object or null), `budget.basis`.

**Verification (verified).** The validator checks the rung against the artifact set
(ERS-4) and against the reported outputs: Rung A requires per-trial rows and timestamps;
A- requires counts; B requires a cluster-robust SE and `k`; C requires only `k`. It then
applies the floor rule: if `rung.claimed = "C"` and `budget` is non-null and `budget.basis`
cites the floor or `k`, the report fails, because a budget built on a number that cannot
fail cannot be checked. Design MUST use `ρ_hi` (ERS-0 §0.5, envelope).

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
