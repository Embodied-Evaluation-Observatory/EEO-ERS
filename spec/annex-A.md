# Annex A — Estimators (normative)

**Version** EEO-ERS 0.9.0-draft · **Status** draft for public comment · **Normative**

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

With unequal cluster sizes, `J` in `deff` is `n₀` for a per-cell rate and the harmonic mean
of `n_i` for a balanced comparison; a report states which. The distinction is small when
`ρ` is small and large when `ρ` is large, which is the regime that matters.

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
CI      = ESS · exp(±1.96 σ)
```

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

**Degenerate replicates:** when a replicate leaves every cluster at 0 or 1, `ρ̂` is
undefined and the replicate is dropped, not clipped. A report states the drop rate.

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

## A.8 Type-I resolution

```
p = (1 + #) / (B + 1),  B ≥ 999  ⇒  resolution_min = 1/(B+1) ≈ 0.001
```

A test whose attainable minimum p-value exceeds `α` cannot reject at `α`, and a table that
reports a Type-I rate below its own resolution is reporting an artefact.

## A.9 Rounding and transcription

A rate published at integer-percent resolution with `n = 100` per cell carries exactly
`s = rate × 100` successes: the transcription into counts is lossless, and a report may
say so. At coarser resolution the transcription adds error to `Var(p̂)` of order
`(0.005)²/3`, which is negligible against typical between-cluster variance but MUST be
acknowledged when `ρ` is below about 0.02.
