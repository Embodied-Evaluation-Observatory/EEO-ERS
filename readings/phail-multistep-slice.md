# PhAIL's multi-step slice: 13 exact bounds, 3 comparisons

The multi-step column of Table 3 is the only place this release prints raw counts: `k/n` for
two- and three-step tasks, 317 runs over 22 live tasks. Everything below is computed from those counts
and nothing else — Clopper-Pearson bounds, and Fisher's exact test for the three pairs the paper's
headline rests on.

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

| A | B | k/n | difference | Fisher p | verdict |
|---|---|---|---|---|---|
| FLUX-mimic-x | GPT-6.2 Astra | 7/18 vs 2/8 | +13.9 pts | 0.667 | **too close to call** |
| FLUX-mimic-x | GPT-6 Astra | 7/18 vs 8/23 | +4.1 pts | 1.000 | **too close to call** |
| Human teleop | FLUX-mimic-x | 19/23 vs 7/18 | +43.7 pts | 0.008 | **separated** |

Read as pairs, that is the state of the release's own headline:

- *video/world models beat LLMs on multi-step tasks* — the two pairs behind it do not separate:
  FLUX-mimic-x 7/18 against GPT-6.2 Astra 2/8 is p = 0.667, and against GPT-6 Astra
  8/23 it is p = 1.000. A 18-point difference in point estimates sits inside a
  bound that is 47 to 62 points wide.
- *human teleoperation is ahead of the strongest autonomous system* — that one separates:
  p = 0.008. It is the only one of the three that does, and it is the comparison the
  paper does not headline.

## Two limits that must be printed beside those rows

**1. The task is the cluster, and these bounds treat trials as independent.** The slice spans
  22 tasks; 317 runs spread over them means
  roughly fourteen runs per task. Per-task counts are not published, so the inflation cannot be
  computed — only asserted as a direction: the true intervals are wider than the ones above, and
  the two `too close to call` verdicts can only get harder to overturn.

**2. These are the raw slice rates, not the calibrated headline.** The paper's `R_p` recalibrates
  across the whole grid; the raw counts are what it prints. A reader comparing the two is comparing
  a design-based count to a model quantity, which is the error the companion page
  (`readings/phail-rung-b-audit.md`) records.

## What it would take to sharpen this

The paper says wider multi-step coverage would sharpen the top of the separation without giving the
number. With per-(policy, task) counts it is a budget computation: the required number of tasks
follows from the between-task spread of the difference — the computation we ran on a 50-task
suite and have not yet published, which is why this page quotes no path for it. Without the
counts, any number quoted here would be an assumption wearing a decimal point.
