# rung B does not hold on PhAIL — and the defect is ERS's

This page applies `spec/rungs.md` §3 (Rung B) to one release's published numbers and prints what
comes out. It is not an assessment of the release. It is an assessment of the clause.

Data: Table 3 of arXiv:2612.16633v1 (2026-12-10), 13 rows, transcribed and
re-checked against the paper's own totals: Runs sum to **3,788** (paper: 3,788), the multi-step slice sums to **k = 80, n = 317** (paper: k = 80, n = 317), rows **13**. Data file `readings/data/phail-table3-2026-12-10.json`, sha256 `727f8f5e69db2945...`.

## 1. The formula, applied as written

`spec/rungs.md` §3 gives Rung B's output as `SE_ind = sqrt(p(1-p)/n)` and
`ESS = n (SE_ind / SE_clust)^2`. Taking `SE_clust` from the release's own printed 95% interval —
half-width / 1.96 — since that is the only standard error it publishes:

| policy | N | SE_ind (pts) | SE_pub (pts) | ESS | ESS/N |
|---|---|---|---|---|---|
| Human teleop | 263 | 1.265 | 1.148 | 319 | 1.21 |
| GPT-6.2 Astra | 100 | 3.915 | 3.546 | 122 | 1.22 |
| FLUX-mimic-x | 200 | 3.290 | 2.934 | 252 | 1.26 |
| Cosmos3 Nano | 504 | 2.131 | 1.913 | 625 | 1.24 |
| Praxis-1 | 263 | 2.977 | 2.679 | 325 | 1.24 |
| Claude Fable 5.2 | 100 | 4.880 | 4.362 | 125 | 1.25 |
| FLUX 3 Action | 522 | 2.139 | 1.913 | 652 | 1.25 |
| GPT-6 Astra | 264 | 3.074 | 2.730 | 335 | 1.27 |
| π0.5 | 252 | 3.148 | 2.806 | 317 | 1.26 |
| GR00T N1.7 | 258 | 3.113 | 2.781 | 323 | 1.25 |
| Gemini 4 Neon | 100 | 4.949 | 4.439 | 124 | 1.24 |
| MolmoAct2 | 482 | 2.244 | 2.041 | 583 | 1.21 |
| Galaxea G0.5 | 480 | 2.199 | 2.015 | 571 | 1.19 |

**13 of 13 policies return ESS > N**, at ratios 1.19 to 1.27. A design effect is `deff >= 1` by construction, and `n_eff = N / deff`, so `n_eff <= N` is structural. The formula has returned a number that cannot exist. Where a cluster-correlated protocol is the case in point — the same task solved by many policies, batched scenes — the true design effect should push the other way, and it does on every row that this formula can reach: it never once reports a value below N.

## 2. Why: the interval belongs to a different estimand than the count

PhAIL's interval is not a counting interval. The paper's headline rate is `R_p`, an empirical-Bayes
posterior mean over 266 task effects, shrunk across tasks and across policies and averaged over the
live task set; the printed interval is the posterior's spread. `N` is a count of judged episodes.

The two are not the same object, and dividing one by the other has no referent:

- The shrinkage borrows information across tasks and across policies, so the posterior SD is
  **legitimately** narrower than the binomial SE of `N` raw trials. Narrower is not cheating; it is
  what a model-based estimate does.
- `ESS = n (SE_ind/SE_clust)^2` asks: how many independent trials would a *design-based* mean need
  to have this SE? If the SE came from a posterior over a model quantity, the answer is not a trial
  count at all — it is the wrong question with a well-formed answer.

This is the estimand-specificity error in `spec/ERS.md` ERS-1, in a new place: the interval belongs
to one estimand, the count to another. ERS-1 forbids exactly this at the point of *reporting*;
Rung B's input condition permits it at the point of *reading*.

## 3. Whose defect

ERS's. Rung B's inputs are: a per-cell rate, **a cluster-robust standard error**, `k`, and `n`. That
is a syntactic condition, and a posterior interval satisfies it. A release can therefore comply and
still hand a reader an effective size that exceeds its own trial count — `ATTACK.md` layer one,
almost verbatim: *a clause that can be satisfied while the number stays unreadable*.

The clause needs one added condition, not a new formula: the SE must be **design-based** — the
sampling variance of the reported mean under the declared cluster structure — and not a posterior
or model-implied variance. A release whose interval is a posterior must say so, and is then at no
rung on that number, rather than at B with an impossible ESS.

Filed as `readings/phail-rung-b-clause-defect.md`, layer 1, target `spec/rungs.md` §3 with
ERS-2. The evidence is the table above; the repro is `python3 tools/phail_audit.py`.

## 4. Why the answer is not "drop to C"

The ladder assumes, at every rung, a **design-based mean over a fixed cell set**: A and A- estimate
it from rows or counts, B from a cluster-robust SE, C brackets how much evidence exists for it
(`[k, N]`). This release's four objects are not those four:

| object | the ladder assumes | this release declares |
|---|---|---|
| trial unit | operation or episode, per-trial rows at A | episode (Table 3 counts runs) |
| cluster | the cell's replicate, with counts per cluster | task, 266 live of 289 cataloged |
| estimand | design-based mean of per-cell rates | posterior mean `R_p` over task effects |
| design | a fixed or stratified grid | sparse partial grid, 23 zero-run live tasks outside the expectation |

Rung C's `[k, N]` is a bracket on the design-based cluster mean; it is not a bracket on a shrunk
posterior predictive. Reading this release at C would assert the very estimand the release
deliberately does not use — and PhAIL's method is the better instrument for its own problem
(sparse grid, session drift, skill specialisation). So the honest statement is not "C"; it is
**this shape is outside the ladder's scope**. That is a portability claim of the standard being
falsified, not a release being demoted.

## 5. What would make the raw rate readable, and what the calibrated rate needs

Two different asks, and only the first is a rung:

- **Per-(policy, task) trials and successes** moves the *raw* rate to **A-**. The paper's own
  posterior is fitted over exactly this table, so publishing it is publication, not measurement.
- **The calibrated rate's variance provenance** — posterior parameter uncertainty, or sampling
  variance — decides whether it can enter any rung at all. Under the proposed condition it cannot
  enter B; it never could. The question that remains is what a release should print instead, and
  that is a spec question this page does not answer.

## 6. Limits of this page

- We read the printed interval as a symmetric 95% interval and divide by 1.96. The paper does not
  state the interval's construction in that detail. If it is an equal-tailed quantile interval,
  the SE proxy differs by a little; the sign of `ESS - N` does not.
- One release, thirteen rows. The structural argument (`deff >= 1`) is general; the magnitudes are
  not.
- Nothing here says PhAIL's number is wrong. The claim is narrower and harder: the standard has no
  way to read it, and says B.
