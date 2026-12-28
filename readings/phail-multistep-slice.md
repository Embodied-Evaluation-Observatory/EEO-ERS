# PhAIL's multi-step slice: 13 exact bounds, 3 comparisons

The multi-step column of Table 3 is the only place this release prints raw counts: `k/n` for
two- and three-step tasks, 317 runs over 22 live tasks. Everything below is computed from those counts
and nothing else — Clopper-Pearson bounds per row, a Newcombe hybrid Wilson interval for each
pair's difference, and Fisher's exact test alongside.

## The 13 rows

| policy | k/n | raw % | exact 95% CI | width (pts) |
|---|---|---|---|---|
| Human teleop | 19/23 | 82.6 | [61.2, 95.0] | 33.8 |
| GPT-6.2 Astra | 2/8 | 25.0 | [3.2, 65.1] | 61.9 |
| FLUX-mimic-x | 7/18 | 38.9 | [17.3, 64.3] | 47.0 |
| Cosmos3 Nano | 9/41 | 22.0 | [10.6, 37.6] | 27.1 |
| Praxis-1 | 6/22 | 27.3 | [10.7, 50.2] | 39.5 |
| Claude Fable 5.2 | 0/8 | 0.0 | [0.0, 36.9] | 36.9 |
| FLUX 3 Action | 12/41 | 29.3 | [16.1, 45.5] | 29.4 |
| GPT-6 Astra | 8/23 | 34.8 | [16.4, 57.3] | 40.9 |
| π0.5 | 6/23 | 26.1 | [10.2, 48.4] | 38.2 |
| GR00T N1.7 | 4/23 | 17.4 | [5.0, 38.8] | 33.8 |
| Gemini 4 Neon | 1/8 | 12.5 | [0.3, 52.7] | 52.3 |
| MolmoAct2 | 3/37 | 8.1 | [1.7, 21.9] | 20.2 |
| Galaxea G0.5 | 3/42 | 7.1 | [1.5, 19.5] | 18.0 |

Widths run 18.0 to 61.9 points. At this slice size the bounds are the
number; the point estimates are decoration. `Claude Fable 5.2` at 0/8 is bounded
above by **36.9%** on a two-sided 95% interval, not by 0. On ERS-13's one-sided reading
the same cell is bounded by `1 - 0.05^(1/8) = 31.2%`. The two differ by
5.7 points because they answer different questions; both
are printed so neither is quoted as 'the' bound.

## The three comparisons

| A | B | k/n | Δ | Newcombe 95% CI | Fisher p | verdict |
|---|---|---|---|---|---|---|
| FLUX-mimic-x | GPT-6.2 Astra | 7/18 vs 2/8 | +13.9 pts | [-24.9, +42.6] | 0.667 | **too close to call** |
| FLUX-mimic-x | GPT-6 Astra | 7/18 vs 8/23 | +4.1 pts | [-23.4, +31.7] | 1.000 | **too close to call** |
| Human teleop | FLUX-mimic-x | 19/23 vs 7/18 | +43.7 pts | [+13.8, +65.0] | 0.008 | **separated** |

The paper states (Sec. 5.1, third bullet; Table 3, arXiv:2612.16633v1) that on the 22 two- and
three-step tasks every autonomous model drops to a calibrated `R_p` in the 7.9–36.6% range, with
overlapping intervals on small sample counts. That range is the calibrated headline, not this
slice's raw `k/n` range: the autonomous rows here run 0.0–38.9% on the raw rates in the table.
The three pairs below are our own reading of the raw `k/n` slice — Newcombe
difference intervals and Fisher exact tests, not the paper's calibrated intervals. The verdict
follows the Newcombe interval (excludes zero); the Fisher p is printed as a second test statistic:

- FLUX-mimic-x against GPT-6.2 Astra: 7/18 vs 2/8, Δ +13.9 pts, Newcombe 95% CI [-24.9, +42.6], Fisher p = 0.667 — too close to call; the interval spans zero.
- FLUX-mimic-x against GPT-6 Astra: 7/18 vs 8/23, Δ +4.1 pts, Newcombe 95% CI [-23.4, +31.7], Fisher p = 1.000 — too close to call; the interval spans zero.
- Human teleop against FLUX-mimic-x: 19/23 vs 7/18, Δ +43.7 pts, Newcombe 95% CI [+13.8, +65.0], Fisher p = 0.008 — the only pair that separates
  in this raw slice. Read the limits below before treating it as a human-over-autonomous result.

## Limits that must be printed beside those rows

**1. The task is the cluster, and these bounds treat trials as independent.** The slice spans
  22 tasks; 317 runs spread over them means
  roughly fourteen runs per task. Per-task counts are not published, so the inflation cannot be
  computed — only asserted as a direction: the true intervals are wider than the ones above, and
  the two `too close to call` verdicts can only get harder to overturn.

**2. Unpaired, over unequal task sets; the policy–task term cannot be removed.** Fisher's test is
  a 2×2 independence test on the raw counts. Each policy ran on a different subset of the 22 tasks
  (n = 18, 8, 23, 23 across the pairs), so there is no matched per-task pairing here and no table
  from which the task-difficulty and session term could be averaged out. A human-over-autonomous
  reading confounds policy with the draw of tasks and sessions. The Newcombe interval likewise
  treats the two policies' trials as independent; it does not pair by task and cannot remove the
  task-difficulty term either.

**3. The PDF human-row aggregation rule is undeclared.** Table 3's human teleop row (19/23) does
  not state whether it keeps a per-task mean or the best run per task; the public site's human row
  now uses the best run per task (author correspondence, sent 2026-12-28 author local time;
  received 2026-12-29, UTC+8). If the PDF row is likewise
  best-of, 19/23 is selection-inflated; this slice does not assume it is a mean.

**4. These are the raw slice rates, not the calibrated headline.** The paper's `R_p` recalibrates
  across the whole grid, and its overlapping intervals are posterior Rasch intervals; the row
  Clopper–Pearson bounds and the Newcombe intervals here are frequentist count statistics on
  the raw `k/n`. A reader comparing the two
  compares a design-based count to a model quantity, which is the error the companion page
  (`readings/phail-rung-b-audit.md`) records.

## What it would take to sharpen this

The paper says wider multi-step coverage would sharpen the top of the separation without giving the
number. With per-(policy, task) counts it is a budget computation: the required number of tasks
follows from the between-task spread of the difference — the computation we ran on a 50-task
suite, published separately in the EEO-Archive findings; this page quotes neither a path nor a
commit for it. Without the counts, any number quoted here would be an assumption wearing a decimal point.
