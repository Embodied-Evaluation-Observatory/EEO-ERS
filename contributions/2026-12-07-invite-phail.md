# Invitation: PhAIL adopts ERS-2 and ERS-6

**Date** 2026-12-07 · **Standard** EEO-ERS 0.9.1-draft
(`10.5281/zenodo.24982255`; concept `10.5281/zenodo.24982254`) · **From** EEO (editor of
EEO-ERS) · **To** the maintainers of PhAIL v1.0 (`github.com/Positronic-Robotics/phail-paper`)
· **Status** outgoing, draft period

## Why PhAIL first

PhAIL is the only release we know of whose artifacts already satisfy Rung A: per-item
placement timestamps, reviewed annotations, and a published protocol that fixes the clock.
Adopting the standard therefore costs PhAIL almost nothing — one column and one table — and
it makes the standard adoptable for everyone else, because the first adopter is also the
existence proof that it can be done at Rung A rather than at Rung C.

## Scope of the pull request: deliberately small

**One column.** In the results tables, beside `N`, add:

| Column | Meaning | Formula |
|---|---|---|
| `J` | operations per episode (or episodes per cell, per the declared clock) | fixed by protocol |
| `ρ̂` | intraclass correlation for the table's clock, with 95% interval | Annex A §A.2, §A.6 |
| `deff` | design effect at that `J` | `1 + (J − 1)ρ̂` |
| `n_eff` | effective sample size | `N / deff` |

Nothing else in the tables changes. No rerun is needed: the numbers are computable from the
metadata PhAIL already publishes, which is what Rung A means.

**One table.** An appendix table of empirical Type-I rates for every test the paper reports,
on a same-model split, with `B ≥ 999`, `p = (1+#)/(B+1)`, and two grid facts printed beside
each rate (ERS-6): `resolution_min = 1/(B+1)`, and `attainable_max` — the largest `p` the
grid can print while still rejecting at `α` (at `B = 999` and a strict rule, `0.049`). The
second is the one that matters: if `attainable_max ≥ α`, the test cannot reject at `α`
whatever the data, and the measured rate is describing a grid rather than a test.

## What the PR must not do

- **Do not** restate the rate or change any published number.
- **Do not** add a design-effect-corrected leaderboard. ERS-2 asks for a column, not a
  rescoring; a rescored board is a different product with a different audience.
- **Do not** adopt ERS-3/5/7 in this PR. Those are attestations and they belong to PhAIL's
  own process, not to a metadata patch.

## Wording for the column caption

> `n_eff = N/deff` with `deff = 1 + (J − 1)ρ̂`, `ρ̂` from one-way ICC(1) on episode clusters
> (per-cell estimates averaged on the variance ratio across cells; the z-scale average is
> printed where it differs by more than 5%). `N` is the operation count, so `n_eff` is in
> operations, not episodes. Reported under EEO-ERS 0.9.1-draft, ERS-2 and ERS-6.

## Why the PR is worth taking

The column is the paper's own recommendation reproduced in the paper's own table, and it
answers a question a reader of the current table cannot answer: how much of the 240 is
evidence. PhAIL already did the expensive part — it published the rows and the timestamps.
The remaining step is arithmetic plus one table, and it is the step that makes the
standard's first adoption real rather than planned.

## Second invitation (same date, different scope)

**RoboTwin 2.0** (arXiv 2506.18088v2) publishes per-task success rates at 1 % resolution
with `n = 100`, which is exactly what Rung A- needs: counts pin the within-cluster mean
square and identify `ρ`. The invitation there is ERS-2 (report `ρ`, `deff`, `n_eff` for the
*suite mean*, with the task as the cluster) and ERS-4/ERS-9 (state that the counts are the
artifact and the rung is A-). No new runs; the tables already published are sufficient, and
`analysis/robotwin_icc.py` in the EEO paper repository shows the arithmetic.

**RoboDojo-RealEval** (arXiv 2607.04434) is at Rung C and is invited only to ERS-6: its
three-evaluator double-blind protocol is a Type-I claim waiting for a calibration table.
A round-level standard deviation is not a clustered standard error, and the invitation says
so plainly rather than asking for a number the release does not have.
