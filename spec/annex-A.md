# Annex A — Estimators (normative)

**Version** EEO-ERS 0.10.0-draft · **Status** draft for public comment · **Normative**

Everything a report must compute is defined here, so that a release can satisfy ERS-2 and
ERS-9 without consulting any other document. Symbols follow ERS-0 §0.1: `k` clusters,
`n_i` trials in cluster `i`, `N = Σ n_i`, `J` the nominal trials per cluster, `m` cells or
strata.

## A.1 Cluster-level rates

```
p̂_i = s_i / n_i                     cluster success rate
p̄   = Σ_i n_i p̂_i / N               size-weighted mean, the participant-average denominator
ρ̂   = (MSB − MSW) / (MSB + (n₀ − 1) MSW)
```

## A.2 Mean squares (one-way, single clustering factor, binary outcome)

**Precondition `k ≥ 2`.** `MSB`, `n₀` and `ρ` all divide by `k − 1`; with one cluster they
are undefined, not zero and not one. A report with `k = 1` does not estimate `ρ` at all:
it falls to the floor form (`n_eff ∈ [1, N]`, ERS-0 §0.5) and flags the configuration under
ERS-8. A validator that instead returns a number for `k = 1` is computing `0/0` with
whatever its floating-point library decided.

```
MSW = Σ_i n_i p̂_i (1 − p̂_i) / (N − k)          within-cluster, pinned by the rates
MSB = Σ_i n_i (p̂_i − p̄)² / (k − 1)             between-cluster, the free component
n₀  = (N − Σ_i n_i² / N) / (k − 1)              effective cluster size
```

`MSW` is determined by the per-cluster counts alone: for a binary outcome the within-cluster
variance is `p(1 − p)` whatever the order of the trials. That identity is why per-cluster
counts suffice at Rung A-. `MSB` is not pinned by the rates' dispersion in the same way —
it carries the spread of the cluster means about the size-weighted grand mean, which is the
component `ρ` divides. A dispersion *ratio* of the form `Σp̂²/Σp̂(1 − p̂)` is an identity in
the counts and therefore not an estimate of `ρ`; `MSB` is.

## A.3 Design effect and effective size

```
deff  = 1 + (J − 1) ρ̂          per cell, at the cell's own J
n_eff = N / deff               N is the trial count, so n_eff is never J/deff
```

`J` in `deff` MUST be the number the report prints in `units.J`, and when cluster sizes
differ that number MUST be `n₀` as defined in A.2. There is no second admitted value: a
"balanced" alternative (a harmonic mean, say) equals `n₀` when sizes are equal and is a
different estimand when they are not — it answers "what if every cluster had the average
size" rather than "what is the design effect of this table". If a report wants the
hypothetical, it prints it as a cross-check under another name; the column itself carries
one `J`, and the validator checks `deff` against exactly that one.

## A.4 Certified floor (Rung C)

```
n_eff ∈ [k, N]        ρ unidentified
ρ → 0  ⇒  n_eff → N        ρ → 1  ⇒  n_eff → k
```

`k` is the floor. A report MUST NOT state `n_eff ≤ k`, and MUST NOT report `k` as a point
estimate of `n_eff`.

## A.5 Retrospective estimate (Rung B)

```
SE_ind  = √(p̂(1 − p̂)/n)
ESS     = n (SE_ind / SE_clust)²  =  n / deff
σ       ≃ 2 SE(SE_clust) / SE_clust
SE(SE_clust) = SE_clust / √(2(k − 1))      if the release does not print SE(SE_clust)
CI      = ESS · exp(±1.96 σ)               requires k ≥ 2 for the default SE(SE_clust)
```

With `k = 1` the default `SE(SE_clust)` does not exist; a report at Rung B with one cluster
MUST print its own `SE(SE_clust)` or state that it cannot bracket `ESS`, and in either case
says so under ERS-8 rather than printing a delta-method interval the data cannot support.

The interval is a delta-method interval on the log ratio. Its width is governed by the
number of clusters, so a narrower bracket requires more clusters, not a better estimate
of `ρ`. When `SE_clust` is an independent-trials standard error, `ESS` returns `n` and the
report is compliant only if it does not also claim a design effect.

## A.6 Interval for `ρ̂` (Rungs A and A-)

**A (per-trial rows):** resample clusters with replacement, `B ≥ 2000`, recompute `ρ̂`
each replicate, take the 2.5th and 97.5th percentiles. Resampling trials instead of
clusters produces an interval that is too narrow by roughly `√deff` and is not compliant.

**A- (per-cluster counts):** the same bootstrap over the `k` count pairs. This is the
bootstrap Rung A- is for; it needs no rows.

**Degenerate replicates:** drop a replicate only when the grand mean is at the boundary —
`p̄ ∈ {0, 1}`, every cluster at the same constant — because then both `MSW` and `MSB` are
zero and `ρ̂` is `0/0`. A replicate in which each cluster is internally constant but the
clusters differ is **not** degenerate: `MSW = 0` and `MSB > 0`, so `ρ̂ = 1` exactly. That
value is defined, it is the most informative point the interval can contain, and dropping
it would truncate the upper bound systematically — worst exactly where the cells are
sparse and near the boundary, which is where the interval is read most carefully. A report
states the drop rate, and states it as a rate over boundary replicates only.

## A.7 Pooling across strata

Two accepted rules, and the report must name one:

```
variance ratio:   ρ̄_V = Σ_s (MSB_s − MSW_s) / Σ_s (MSB_s + (n_s − 1) MSW_s)
Fisher-z average: z̄ = mean_s artanh(ρ̂_s),   ρ̄_z = tanh(z̄)
```

They answer slightly different questions when strata differ in base rate — the variance
ratio is the ICC of the stratified data, the z-average is the mean of the stratum
correlations — and they can differ by more than 5% on real tables. A report SHOULD print
both when they do, and MUST say which one its headline uses.

## A.8 Type-I resolution and attainable maximum

```
p = (1 + #)/(B + 1),  # = 0 … B,  B ≥ 999
resolution_min = 1/(B + 1)                      the grid's step; an equality, not a bound
attainable_max(α) = max{ (1 + n)/(B + 1) : (1 + n)/(B + 1) < α },  n = 1 … B
```

Two different quantities, and the standard asks for both. `resolution_min` is the smallest
`p` the grid can print, and it is *exactly* `1/(B + 1)`: a table that claims a finer
resolution is reporting a `p` its own grid cannot produce, and a table that claims a coarser
one is hiding counts it did have. `attainable_max(α)` is the largest `p` the grid can print
while still rejecting at `α` — `2/51 ≈ 0.039` at `B = 50`, `49/1000 = 0.049` at `B = 999`
under a strict `<`, and `0.050` at `B = 999` under `<=`. That ceiling, not the measured rate,
is what bounds a nominal test. It is by construction `≤ α`, so it can never exceed `α` and is
never evidence against the test; an observed rate above it is a diagnostic — the pooled
null is not exactly exchangeable — not a violation. The failure is the **empty grid**:
`attainable_max(α) = 0` means no `p` on the grid is below `α`, so the test cannot reject at
its own level on any data and no Type-I measurement of it means anything. `α = 0.001` at
`B = 999` is that case: `B ≥ 999` fixes the step at `0.001`, not the relation between the
step and `α`.

These are two grids, and confusing them is the error this annex exists to prevent.
`resolution_min` belongs to the `p`-value grid, whose step is `1/(B + 1)`. The Type-I
**rate** is a frequency over `R` replications, with step `1/R` — but it is also *printed to
`d` decimals*, so the consistency check is not `rate·R ∈ ℤ`:

```
with a printed count:  rate == round_half_up(successes / R, d)      exact; integer arithmetic
without one:           |rate − c/R| ≤ 0.5·10⁻ᵈ for some integer c   informative only if R·10⁻ᵈ < 1
```

`67/1600` printed as `0.042` gives `67.2` counts: a correct rounding that a plain integrality
test would reject, along with a quarter of any honest three-decimal table. With the count
printed the comparison is against the rounded value itself, so `17/400 = 0.0425` must print
`0.043`; `0.042` sits half a unit away and is rejected. The rounding is computed as
`(2·s·10^d + R) // (2R)`: `s/R` is generally not binary-representable (`17/400 = 0.0425` is
neither), and a float `round` is half-to-even, so on the exact tie the check exists to
adjudicate the verdict would be decided by parity rather than by the rule. Without a count the distance bound
cannot separate a correct rounding from a wrong grid whenever the printed precision is
coarser than the grid — at `R = 1600, d = 3` it accepts every three-decimal rate — which is
why the count is the form the standard prefers.

**`R` must be the grid of the rate it accompanies.** A per-cell rate is over the splits of
one cell (400 for a 400-split, 4-object table), a per-policy rate over four cells (1600), a
pooled rate over the pool (3200). Adjacent levels are one factor apart, and at three
decimals the arithmetic cannot always see it: `0.05875` is exactly `188/3200`, and the printed
`0.059` is `0.8` from `188.8` — inside the slack at `R = 3200`, which is `1.6`. So the level
is **declared** (`replications_basis`), and the arithmetic is a consistency check at the
declared level, not a proof that the level is right. What the level check does buy is the
case that matters most: a count from a 1600-split table printed against a 400-split grid is
off by a visible amount, and is rejected.

## A.9 Rounding and transcription

A rate published at integer-percent resolution with `n = 100` per cell carries exactly
`s = rate × 100` successes: the transcription into counts is lossless, and a report may
say so. At coarser resolution the transcription adds error to `Var(p̂)` of order
`(0.005)²/3`, which is negligible against typical between-cluster variance but MUST be
acknowledged when `ρ` is below about 0.02.
