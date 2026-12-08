# Changelog — EEO-ERS

Clause numbers are permanent. Every entry names the clause IDs it touches, so a reader
citing `ERS-2` can find every change that clause ever had. The 0.9 series is a draft;
amendments are made in place only while the series is draft, and each one is recorded here
against its clause.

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
`tools/`. The review rounds 1–4 — the `resolution_min` equality, Rung C taking `k` and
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

**ERS-1 (per cell, not all cells).** "Every cell holds one cluster" missed mixed suites: ten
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
  This is intentional, and it is the clause most likely to be argued with in review.
