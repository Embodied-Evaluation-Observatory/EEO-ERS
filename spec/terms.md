# ERS-0 — Terms

**Version** EEO-ERS 0.10.2-draft · **Status** draft for public comment · **Normative**

This section is normative. Every other clause in the standard uses these words with
exactly the meanings given here, and a report that uses them differently is not
compliant, however good its numbers are. The definitions are deliberately narrow: they
name the object a number is about, not the machinery that produced it.

## 0.1 Units of measurement

**Trial unit** — the unit that receives one binary outcome. Synonyms in the literature
include *attempt*, *rollout*, *trial*. A report MUST say which of these it means and
MUST NOT use two of them for one object.

**Scope of the endpoint** — this standard governs binary endpoints. A report whose only
outcomes are continuous — latent prediction error, effective rank, spectral statistics,
distance to a goal in representation space — is outside it: such an outcome has no trial
unit, so no conformance report can be assembled from one, and it MUST NOT claim
conformance. A report that carries both MUST name the binary endpoint its downstream
decision consumes — success at a declared budget, a verifier's acceptance — and that
endpoint is the trial unit. The scope is stated rather than left to inference because a
standard that does not say what it excludes lets every excluded report be read as
compliant.

**Operation** — an action performed by the robot inside an episode (a placement, a grasp,
an insert). Operations are trials only when the reported event is defined per operation.

**Episode** — one run of one task by one policy, from reset to termination. An episode
contains zero or more operations and yields one task-level outcome. An episode is the
canonical *cluster* for operation-level outcomes, and the canonical *trial* for
task-level outcomes. Which one it is must be stated, because the same word covers both.

**Cell** — the reporting unit of a leaderboard: a (policy, task) or (policy, object) pair,
or any declared finest cross-classification. Whether a cell is a cluster or a stratum
depends on the estimand, and the dependency runs one way only:

- **estimand = a population average over cells** (a suite mean) → the cell *is* the cluster,
  and the between-cell share is the correlation that matters;
- **estimand = that cell's own rate** → the cell *is* the stratum, and the cluster is the
  nesting inside it (episode, session, task instance); if trials inside the cell are
  independent, the cell has no cluster at all.

**A cell is not a cluster by default.** Most level errors in this area come from assuming
it is — including two in the technical report that motivates this standard (a suite-level
design effect moved onto a single cell, and a between-task share read as a per-cell one).

**Cluster** — the unit within which outcomes are assumed correlated, and which is
therefore resampled as a block. The cluster is fixed by the nesting, not by the cell:
operations in one episode cluster on the episode; rollouts in one task cluster on the
task; cells in one suite cluster on the cell only when the estimand is a suite mean.

**Stratum** — a set of clusters, or of cells, sharing a design feature (policy, setting,
embodiment, pipeline). Which of the two depends on the estimand, exactly as for **Cell**.
Strata are averaged, not pooled blindly; the averaging rule is part of the report (ERS-2).

**N** — the number of trials in the reported unit (operations or episodes, per the
declared trial unit). **J** — the number of trials per cluster (the design's nominal
cluster size; `n₀` when sizes differ, see Annex A). **k** — the number of clusters. **m**
— the number of cells or strata averaged.

## 0.2 The triple

Every rate is about an object fixed by three choices, called the **triple**:

1. **trial unit** — what counts as one observation (operation, episode, rollout);
2. **cluster unit** — what is assumed to correlate (episode, task, cell, none);
3. **estimand** — the quantity being estimated, which is one of:
   - **per-cell rate** — the success rate of one declared cell, taken as a property of
     that cell;
   - **population average** — a mean over cells, whose target is the population of cells
     the suite samples (the *cluster-average* form), or the population of trials
     (the *participant-average* form).
   
   When the two forms differ, the report MUST say which it reports. They are different
   numbers on the same data whenever cluster size is informative, and a budget built on
   one is not a budget for the other.

**Single cluster per cell** — the structural condition **one cluster per cell**, counted
off the released cluster table: every cell contains exactly one cluster, so the between-cell
variation *is* the between-cluster variation. (`triple.cell == triple.cluster_unit` is its
frequent case, not its definition: a `(policy, task)` cell whose cluster unit is `task`
has one cluster per cell while the two strings differ, and that is exactly the shape in
which a between-task share gets read as a per-cell one.) In that case a report MUST set `single_cluster_per_cell: true`, MUST declare a
population-average estimand, and MUST NOT present the between-cell share as a per-cell
design effect. The two numbers answer
different questions — "how much do tasks differ from each other" versus "how much does a
task's own outcome vary with its episodes" — and a suite whose cells are its clusters has
no within-cell correlation to report. This condition is checked mechanically (ERS-1), not
merely defined here.

**Clock (τ)** — the definition of the event: the time threshold at which an operation
counts as completed, or the terminal condition for a task-level outcome. A rate without
a clock is not a rate about anything in particular, because the same release at τ = 30 s
and τ = 120 s gives different rates, different correlations and different design effects.

**Booking** — how non-outcomes are counted. **Censoring** removes an operation from the
denominator at the moment the clock expires; **ghosting** keeps it in the denominator as
a failure. The two produce different rates from the same log, so the rule MUST be printed,
not inferred from the code.

## 0.3 Compliance states

Each clause is checked one of three ways, and the state is part of the clause, not a
property of the validator's mood:

**verified** — a third party can recompute the claim from the released artifacts, or
check it mechanically against them (clauses ERS-2, ERS-4, ERS-8, ERS-9). A verified
clause is *pass* or *fail*; there is no middle state, and "we believe it is right" is a
fail.

**attested** — the claim cannot be recovered from the data — a pre-registration cannot be
reverse-engineered from a results table, and a seed cannot prove it was fixed before the
run. The claim is carried by a signed statement from a named maintainer with a dated
evidence link (clauses ERS-3, ERS-5, ERS-6, ERS-7). An attested clause is *attested*,
*missing* or *contradicted*; a validator checks the presence and shape of the attestation,
and the reader checks the evidence.

**declared** — the claim is a declaration whose content a machine can only test for
completeness (clauses ERS-1, ERS-10). A declared clause is *complete* or *incomplete*.

A report that mixes these up — treating a declaration as a verification, or an
attestation as a computation — is not compliant, because the reader can no longer tell
what was checked by whom. That distinction is the reason the standard has a schema at
all.

**What ACCEPTED means.** A report is ACCEPTED when every MUST that applies at its declared
rung is satisfied *in the state its clause declares*: a verified clause is satisfied by
recomputation, an attested clause by a complete, dated, signed statement whose evidence
link resolves, a declared clause by a complete declaration. An attested clause that lacks
its attestation is *missing*; it is never treated as a pass, and an attestation is never
counted as a recomputation. The validator reports the three states separately, so a reader
can see how much of the verdict rests on recomputation and how much on a signature.

## 0.4 Rungs

**Rung** — how much a release's artifacts allow an analyst to compute, independent of
how good the benchmark is. The four rungs are defined in `spec/rungs.md`:

- **A** — exact: per-trial outcomes, cluster identifiers and the timestamps that fix the
  clock;
- **A-** — aggregate-exact: per-cluster counts only;
- **B** — retrospective: a per-cell rate with its cluster-robust standard error and the
  cluster count;
- **C** — certified floor: the cluster count `k` and the trial count `N`, which is the
  interval `[k, N]` the floor is.

A rung is a statement about artifacts, never about quality: a C-level release is not a
worse benchmark than an A-level one, it is a less auditable one. **Certified floor** —
the number of independent observations `k` clusters can stand behind, `k` itself, with
`n_eff` unidentified above it.

## 0.5 Estimators named by this standard

**ICC(1)** — the one-way intraclass correlation for a binary outcome with a single
clustering factor: `ρ = (MSB − MSW)/(MSB + (n₀ − 1)MSW)`, with `MSB`, `MSW` and `n₀`
defined in Annex A. This is the estimator ERS-2 refers to unless the report names
another one and states its formula.

**Design effect (deff)** — `deff = 1 + (J − 1)ρ`, the factor by which the variance of a
rate exceeds the independent-trials variance under the declared clustering.

**Effective sample size (n_eff)** — `n_eff = N/deff`. `N` is already the trial count, so
`n_eff` is never `J/deff`, and it is never `k` unless `ρ = 1`.

**Certified floor** — `k`, and the interval `[k, N]` that `n_eff` is known to lie in when
`ρ` is unknown. `k` is the bottom of that interval.

**Envelope** — the upper bound on `ρ` used for design (`ρ_hi`), as distinct from the point
estimate used for reporting. A design built on a floor cannot fail and therefore cannot
be checked; a design built on an envelope can.

## 0.6 Words this standard avoids

- **"effective N"** without a unit — always write `n_eff` with its trial unit.
- **"trials per cell"** for an operation count — say operations, and say clusters.
- **"n_eff ≤ k"** — the inequality is the other way; see §0.5 and `spec/rungs.md`.
- **"significant"** without the null calibration of ERS-6.
