# Clause × rung matrix

**Version** EEO-ERS 0.11.0-draft · **Status** draft · **Normative**

Generated from `schema/clauses.json` by `tools/gen_matrix.py`; do not edit by hand.

| Clause | Requirement | Title | Verification | Rung A | Rung A- | Rung B | Rung C |
|---|---|---|---|---|---|---|---|
| **ERS-1** | MUST | Declare the triple before the number | declared | ● | ● | ● | ● |
| **ERS-2** | MUST | Print the effective-size column | verified | ● | ● | ● | ◐ floor form |
| **ERS-3** | MUST | Pre-register the scoring | attested | ● | ● | ● | ● |
| **ERS-4** | MUST | Ship artifacts sufficient for third-party recomputation | verified | ● rows + cluster id + timestamps + digest | ● per-cluster counts, one row per cluster, + digest | ● rate + clustered SE + k | ● k + N |
| **ERS-5** | MUST | Make the headline recomputable | attested | ● | ● | ● | ● |
| **ERS-6** | MUST | Calibrate the null and print the table | attested | ● | ● | ● | ○ if the release prints a p-value or a significance claim |
| **ERS-7** | MUST | State annotation provenance and run the sensitivity | attested | ● | ● | ● | ○ if the release's rates are classifier-derived rather than human-reviewed |
| **ERS-8** | MUST | Handle the degenerate cells explicitly | verified | ● | ● | ● | ● |
| **ERS-9** | MUST | Report the rung, name the estimator, never spend the floor | verified | ● | ● | ● | ● |
| **ERS-10** | MUST | Version the standard and open it to comment | declared | ● | ● | ● | ● |
| **ERS-11** | MUST | Calibrate the judge before you trust the number | verified | ○ if any reported outcome is produced by a model, classifier or script rather than a human | ○ if any reported outcome is produced by a model, classifier or script rather than a human | ○ if any reported outcome is produced by a model, classifier or script rather than a human | ○ if any reported outcome is produced by a model, classifier or script rather than a human |
| **ERS-12** | MUST | Name the planner and print its budget | verified | ○ if the reported success rate depends on planning with a learned world model | ○ if the reported success rate depends on planning with a learned world model | ○ if the reported success rate depends on planning with a learned world model | ○ if the reported success rate depends on planning with a learned world model |
| **ERS-13** | MUST | Report seed dispersion, print the bounds and declare the floor | verified | ○ if the headline comes from stochastic training runs that report seeds, or any latent diagnostic classifies runs | ○ if the headline comes from stochastic training runs that report seeds, or any latent diagnostic classifies runs | ○ if the headline comes from stochastic training runs that report seeds, or any latent diagnostic classifies runs | ○ if the headline comes from stochastic training runs that report seeds, or any latent diagnostic classifies runs |

**Legend.** ● required in full (where ERS-4 names an artifact set for the rung, that set) · ◐ required in the floor form of `spec/rungs.md` §4 (print `k` and `[k, N]`, never a point value) · ○ conditional, and the cell says on what: **ERS-6** if the release prints a p-value or a significance claim; **ERS-7** if the release's rates are classifier-derived rather than human-reviewed; **ERS-11** if any reported outcome is produced by a model, classifier or script rather than a human; **ERS-12** if the reported success rate depends on planning with a learned world model; **ERS-13** if the headline comes from stochastic training runs that report seeds, or any latent diagnostic classifies runs.

**How to read it.** A row says what a report must do; a column says what a release's artifacts allow. The matrix is not a ranking: Rung A is more auditable, not better, and `deff` depends on `J` and on the cluster definition before it depends on the benchmark.

**Vertical reading is the useful one.** A benchmark that can only reach Rung C still owes ERS-1, ERS-2, ERS-3, ERS-4, ERS-5, ERS-8, ERS-9 and ERS-10: 8 of the 13 clauses apply in full or in floor form, 5 are conditional (ERS-6, ERS-7, ERS-11, ERS-12, ERS-13), and none of the 8 needs a per-cell row from the release. By state: 7 verified (ERS-2, ERS-4, ERS-8, ERS-9, ERS-11, ERS-12, ERS-13), 4 attested (ERS-3, ERS-5, ERS-6, ERS-7), 2 declared (ERS-1, ERS-10). That is why the floor form exists: a release with nothing but a success rate, a cluster count and a trial count still has 8 obligations it can meet.
