# A candidate report for PhAIL — and the list of what it still owes

`report.candidate.json` is an EEO-ERS report for **PhAIL** (`https://phail.ai`), filled from what the
release has published: the paper *PhAIL: Real-Robot Policy Benchmarking from First Principles*
(arXiv 2612.16633v1, 2026-12-10) and the leaderboard it describes. Every value in it is quoted from
that paper; nothing is inferred, and nothing is filled to make the file look finished.

**This is not an adoption, and it is not a registry row.** Under `registry.md`, only the release can
enter its own row, and only the release can sign. This file exists to make the remaining work a list
instead of a reading exercise: an editor of record reads the list, adds what only they can add, and
signs. If the list is wrong, the report is wrong — that is the point of writing it down.

**The rung is `out-of-ladder`, and that is a finding about ERS, not about PhAIL.** Rung B's formula,
applied to this release's printed intervals, returns an effective sample size larger than its own
trial count on all thirteen rows — which `deff >= 1` makes arithmetically impossible. The cause is
that the published interval is a posterior over a model quantity while `N` is a count of episodes:
two estimands, one division. Two artifacts carry the argument:
`readings/phail-rung-b-audit.md` (the thirteen rows and the diagnosis) and
`readings/phail-rung-b-clause-defect.md` (the clause defect, filed against ERS itself). The
schema enumerates `A, A-, B, C` and therefore cannot hold this value: the file below fails
`ERS-9 R-SCHEMA` on purpose, and that failure is the gap printed by our own validator.

## What is filled, and where it comes from

| Field | Value | Source |
|---|---|---|
| `triple.clock.tau_s` | 240 | §4, "the episode time cap to T = 240 s" |
| `triple.trial_unit` | `episode` | Table 3 counts runs, not operations |
| `triple.cluster_unit` | `task` | §4: a cell is a policy on a task; the task is the cluster the posterior pools over |
| `triple.estimand` | suite mean over 266 live tasks (289 catalog) | Table 3 caption and its footnote |
| `triple.booking.censoring` | runs at the cap are failures; LLMs ran to 480 s and are scored at 240 s | §4 and §5.1 |
| `units.N` | 3 788 | Table 3 footnote, "3,788 judged trials" |
| `units.k` | 266 | Table 3 caption, "266 tested live tasks (289 in catalog)" |
| `rung.claimed` | `out-of-ladder` | rung B's formula returns `ESS > N` on 13 of 13 policies; see `readings/phail-rung-b-audit.md` |

## What is empty, and why each empty is a fact rather than an omission

- **`report.release`** — absent. The paper names no snapshot id, no date for the leaderboard it
  prints, and no commit. An empty string would look like a value; a missing key fails the schema
  with `'release' is a required property`, which is the honest state. This is the first thing
  identity-wise that only the release can supply.
- **`cells`, `clusters`** — empty. Table 3 publishes `Runs` and `Raw %` per policy, not per task.
  Filling `cells` would mean inventing per-cell successes from a percentage, which is the defect
  this repository keeps recording.
- **`correlation.rho`, `deff`, `n_eff`** — absent, and deliberately so. The published interval is a
  posterior over 266 task effects: a cluster-aware number, but not a design-based standard error, so
  there is nothing here for `rho` to be computed from. Substituting it into rung B's formula returns
  `ESS > N` on all thirteen rows (`readings/phail-rung-b-audit.md`), which is not an estimate of
  `n_eff` but a demonstration that `n_eff` is not defined for this quantity.
- **`preregistration`, `artifacts`, `annotation`, `attestations`** — absent. Each is something a
  person signs; inferring one from the paper would be the error ERS-3 R-3.2 names.

## The distance, quoted from the validator

```
python3 tools/validate.py examples/phail/report.candidate.json
```

```
REJECTED  PhAIL — Physical AI Leaderboard, physical DROID suite  rung out-of-ladder
  [       fail] ERS-10 R-SCHEMA  schema violation at report: 'release' is a required property
  [       fail] ERS-9 R-SCHEMA  schema violation at rung/claimed: 'out-of-ladder' is not one of ['A', 'A-', 'B', 'C']
  [       fail] ERS-2 R-2.3  no cluster table with at least two clusters: rho cannot be recomputed at this rung
  5 passed, 0 attested, 0 warnings, 15 not satisfied, 3 vacuous
  blocking clauses: ERS-10, ERS-2, ERS-3, ERS-4, ERS-5, ERS-6, ERS-7, ERS-8, ERS-9
```

The second `fail` line is the one to read twice. `ERS-9` fails because the schema's enumeration is
`A, A-, B, C` and the honest value is none of them: the ladder has no word for a release whose
estimand is a posterior predictive. That is the missing clause, not a missing field.

`python3 tools/init_report.py --check examples/phail/report.candidate.json` prints the same items
field by field, with the clause, the rule and what to put. They sort into four kinds of work, and the
first kind is much cheaper than the rest:

1. **One line each — identity.** a snapshot id, its date, a commit. Three strings.
2. **One table — the evidence.** `ERS-2 R-2.3`: *no cluster table with at least two clusters, so
   `rho` cannot be recomputed*. A 266-row table of per-task trials and successes, per policy, is the
   single artifact that puts the **raw per-cell rate** at **A-**. A- is the second of four rungs —
   `A` is the strongest, and needs per-trial rows with timestamps on top of the counts. PhAIL already
   holds these numbers — the posterior is fitted over exactly those counts — so this is publication,
   not measurement. Note the estimand: it is the **raw** rate that reaches A-. The calibrated rate is
   a model quantity, and no rung applies to it at all (see the next item).
3. **Signatures.** `ERS-3` (protocol fixed before the first scored run), `ERS-5` (the headline
   reproduced), `ERS-7` (annotation quality). No one else can write these.
4. **One sentence of provenance, and it is new.** Is the calibrated rate's interval a posterior
   parameter uncertainty or a sampling variance? The answer decides whether the calibrated number can
   enter any rung — under the clause this repository is now proposing
   (`readings/phail-rung-b-clause-defect.md`), a posterior interval cannot enter B at all, and
   the release should be able to say which kind it has without measuring anything.

## Two things the release should settle about its own table

- **The system count is not in dispute: it is thirteen.** Table 3 has thirteen rows, their `Runs`
  sum to 3,788, and the abstract's "eight robot policies, four zero-shot large language models, and
  human teleoperation" is 8 + 4 + 1 = 13. An earlier draft of this file recorded an ambiguity of
  twelve against thirteen; that was wrong, the release's own table settles it, and the count is
  thirteen. `units.declared_cells` stays empty for a different reason — the column set is per policy,
  not per cell.
- `Raw %` is printed beside the calibrated rate, which is the right instinct (ERS-8). The two differ
  by up to 1.6 points (`GPT-6.2 Astra` 81.0 against 81.1, `Cosmos3 Nano` 62.9 against 64.5), and the
  prose quotes the calibrated one. In an ERS report that choice is a field, not a habit: the reported
  rate must be the one the estimator produces, and the interval must be at its own size.

## Regenerating this list

```
python3 tools/validate.py examples/phail/report.candidate.json                 # verdict
python3 tools/init_report.py --check examples/phail/report.candidate.json      # field by field
```

Neither command writes anything. When the release supplies its identity, its per-task counts and
its signatures, the same two commands are how it finds out it is finished — and at that point the
row in `registry.md` is the release's to add, not ours.
