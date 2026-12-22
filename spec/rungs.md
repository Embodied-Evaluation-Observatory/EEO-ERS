# The compliance ladder (normative annex, referenced by ERS-9)

**Version** EEO-ERS 0.11.0-draft · **Status** draft for public comment · **Normative**

A rung states what a release's artifacts allow an analyst to compute. It does not state
how good the benchmark is. Every report MUST declare one rung (ERS-9) and MUST meet that
rung's inputs and outputs below. Annex A carries the formulas; this section carries the
rules.

**Rungs describe artifact conditions, not quality.** A- is not a weaker form of A: it is
the exact rung that does not require timestamps, and for a per-cluster binary outcome the
counts carry every number A carries except the clock. C is not a worse benchmark than A:
it is a benchmark whose artifacts do not support more than a structural bound. Reading the
letters as grades is the one misreading this annex cannot prevent mechanically, so it is
stated here in words, and `registry.md` records rungs without ranking them.

## 1. Rung A — exact

**Inputs (all required):** per-trial binary outcomes; the identifier of the cluster each
trial belongs to; the timestamps that fix the clock (per-operation timing for an
operation-level clock, or the terminal condition for a task-level one); a schema version
for each artifact.

**Outputs (all required):** `ρ̂` computed from the trials, with an interval; `deff` per
cell at the declared `J`; `n_eff = N/deff` per cell; a statement of the estimator.

**What it certifies:** the estimand *and* the clock. An analyst can vary the clock and the
cluster and watch the number move, which is the only way to show that the reported rate
is about the object it claims. This is the only rung at which the estimand is checked
rather than declared.

**What it cannot certify:** the process behind the numbers — pre-registration, blinding,
annotator identity. Those are attested, never verified (ERS-3, ERS-7).

## 2. Rung A- — aggregate-exact

**Inputs:** per-cluster counts — `n_i` trials and `s_i` successes in cluster `i` — the
identifier of each cluster, and nothing finer.

**Outputs:** the same numbers as Rung A, exactly, with an interval from resampling
clusters rather than trials.

**Why it is exact and not an approximation.** For a binary outcome the within-cluster mean
square is pinned by the rates,
`MSW = Σ_i n_i p̂_i(1 − p̂_i) / Σ_i (n_i − 1)`, so the counts already carry everything the
estimator needs except the between-cluster dispersion, which is what `MSB` measures. `n₀`
follows from the `n_i`. The only free component is the one `ρ` divides, which is why `ρ`
is identified at this rung. The distinction matters in one direction: a dispersion
*ratio* assembled from the same rates can be an algebraic identity, but `MSB` is not.

**What it cannot certify:** the clock. The release's definition of the event is taken as
given, so the estimand is declared, not verified. Timestamps belong to Rung A for exactly
this reason, and a rung that lacked them was separated out rather than being called
"A, if rows ship".

## 3. Rung B — retrospective

**Inputs:** a published per-cell rate `p̂`; its **cluster-robust** standard error
`SE_clust`; the number of clusters `k`; the trial count `n`.

**Outputs:** `SE_ind = √(p̂(1 − p̂)/n)`; `ESS = n (SE_ind/SE_clust)² = n/deff`; an interval
by the delta method on the log ratio, `ESS·exp(±1.96σ)` with
`σ ≃ 2 SE(SE_clust)/SE_clust` and `SE(SE_clust) = SE_clust/√(2(k−1))` when the release
does not print it. A narrower bracket requires more clusters than the release reports, not
a better estimate of `ρ`.

**What it cannot certify:** the correlation model. `ESS` is an estimate of `n_eff` under
the assumption that the published SE is a genuine cluster-robust one; if it is an
independent-trials SE, the formula returns `n` and the silence is invisible.

## 4. Rung C — certified floor

**Inputs:** the number of clusters `k` and the trial count `N` — those two, and nothing
finer. `N` is not optional: the rung's own output is the interval `[k, N]`, and `[k, ?]`
is not an interval.

**Outputs:** `k` certified observations, and the interval `[k, N]` that `n_eff` is known
to lie in. `ρ` is unidentified inside that interval.

**Degenerate case.** With `k = 1` the interval is `[1, N]`: `ρ` is not merely unidentified
but unidentifiable, and the report says so under ERS-8 rather than estimating a correlation
from a single cluster.

**The rule that makes this rung usable.** `n_eff` tends to `k` as `ρ → 1` and to `N` as
`ρ → 0`, so **`k` is the floor, not a ceiling**. A report MUST NOT write `n_eff ≤ k`, and
MUST NOT treat `k` as an upper bound on anything. What `k` certifies is how much a report
can stand behind: "our 240 operations across 30 episodes certify 30 independent
observations, and the release carries no evidence that the count rises above them".

**The rule that keeps this rung honest.** A certified floor is a floor on *claims*, not a
licence to *design*. A budget built on `k` cannot fail and therefore cannot be checked, so
design MUST use an estimated `ρ` and its envelope (`ρ_hi`), never the floor. A report at
Rung C that presents a budget or a sample-size recommendation derived from the floor is
non-compliant (ERS-9, validator rule R-9.3, registered in `schema/clauses.json`).

## 5. What moves between rungs

A benchmark moves up by releasing artifacts, not by re-running:

| Move | Cost to the release | What it buys |
|---|---|---|
| C → A- | publish per-cluster counts | `ρ`, `deff`, `n_eff` and an interval, exactly |
| A- → A | publish per-trial rows and timestamps | the clock, and with it the estimand |
| B → A- | publish counts instead of a summary SE | removes the SE's provenance problem |
| C → B | publish a per-cell rate and its cluster-robust SE | an estimate in place of a bound, at the cost of trusting the SE's provenance |
| A- → B | — | not a move; B is weaker |

A release that publishes nothing new but relabels its rung downward is compliant, and it
is the cheapest correct action available to a benchmark whose artifacts do not support
its current claims.

## 6. Rungs are not comparable across release shapes

Rungs describe artifacts. A 50-task suite whose cells *are* the clusters and a 16-cell
grid whose cells *contain* 26–47 clusters can both be Rung A- and still answer different
questions: the first yields a between-cell share for a suite mean, the second a
within-cell correlation for a per-cell rate. A clause-by-rung matrix says what can be met
where; it is not a quality ranking, and `deff` depends as much on `J` and on the cluster
definition as on `ρ`. The two shapes also produce different *readings* of the same
statistic: for a suite mean over cells that are clusters, the between-cell share is the
signal; for a per-cell rate over cells that contain many episodes, the within-cell
correlation is. A rung certifies that a number can be computed, never which of the two it
is — that is ERS-1's job, and ERS-1 checks it.
