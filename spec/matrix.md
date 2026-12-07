# Clause × rung matrix

**Version** EEO-ERS 0.9.0-draft · **Status** draft · **Normative**

Generated from `schema/clauses.json` by `tools/gen_matrix.py`; do not edit by hand.

| Clause | Requirement | Title | Verification | Rung A | Rung A- | Rung B | Rung C |
|---|---|---|---|---|---|---|---|
| **ERS-1** | MUST | Declare the triple before the number | declared | ● | ● | ● | ● |
| **ERS-2** | MUST | Print the effective-size column | verified | ● | ● | ● | ◐ floor form |
| **ERS-3** | MUST | Pre-register the scoring | attested | ● | ● | ● | ● |
| **ERS-4** | MUST | Ship artifacts sufficient for third-party recomputation | verified | ● rows + cluster id + timestamps | ● per-cluster counts | ● rate + clustered SE + k | ● k only |
| **ERS-5** | MUST | Make the headline recomputable | attested | ● | ● | ● | ● |
| **ERS-6** | MUST | Calibrate the null and print the table | attested | ● | ● | ● | ○ conditional |
| **ERS-7** | MUST | State annotation provenance and run the sensitivity | attested | ● | ● | ● | ○ conditional |
| **ERS-8** | MUST | Handle the degenerate cells explicitly | verified | ● | ● | ● | ● |
| **ERS-9** | MUST | Report the rung, name the estimator, never spend the floor | verified | ● | ● | ● | ● |
| **ERS-10** | MUST | Version the standard and open it to comment | declared | ● | ● | ● | ● |

**Legend.** ● required in full (at Rung A-/A the artifact set is the one ERS-4 names for that rung) · ◐ required in the floor form of `spec/rungs.md` §4 (print `k` and `[k, N]`, never a point value) · ○ applies only when the release makes the corresponding claim.

**How to read it.** A row says what a report must do; a column says what a release's artifacts allow. The matrix is not a ranking: Rung A is more auditable, not better, and `deff` depends on `J` and on the cluster definition before it depends on the benchmark.

**Vertical reading is the useful one.** A benchmark that can only reach Rung C still owes ERS-1, 3, 5, 8, 9 and 10, and six of the ten clauses need no per-cell data at all — four are declarable or attestable and two ask only for `k` and a count. That is why the floor form exists.
