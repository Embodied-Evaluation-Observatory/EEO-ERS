*Correction (recorded in the CHANGELOG for the next version): an earlier version of this file,
deposited in 1.0.1, placed the `out-of-ladder` rejection in the evidence position for §3's input
condition, and named one command for two findings. That placement was wrong. The rejection is
evidence for the declaration-slot decision (§5), and the second finding is a computation of ours on
PhAIL's printed intervals, not the validator's output. A third mislabel — the probe's silence on
whether any code reads the field taken for a checked fact — is listed with these two in the CHANGELOG
entry, which carries the full enumeration and the archived hash.*

Layer:     clause
Target:    spec/rungs.md §3 (Rung B — retrospective), inputs "its cluster-robust standard error";
           with ERS-2 / R-2.3 (the blocker the probe found) and ERS-4 R-4.7 (the artifact check
           that never runs)
Quoted:    "Inputs: a published per-cell rate p̂; its **cluster-robust** standard error SE_clust;
           the number of clusters k; the trial count n."  ·  "What it cannot certify: … ESS is an
           estimate of n_eff under the assumption that the published SE is a genuine
           cluster-robust one; if it is an independent-trials SE, the formula returns n and the
           silence is invisible."
Ran:       python3 tools/probe_rung_b.py            — Finding A, and the schema half of B
           python3 tools/phail_audit.py --check      — Finding B, the formula on PhAIL's printed intervals
           grep -c se_clust tools/validate.py || true — 0 lines (exit 1 on no match, hence `|| true`):
                                                        no rule reads the field B2 already refuses
Observed:  B1 REJECTED, blocking clause ERS-2, `R-2.3 no cluster table with at least two clusters`;
           no rule prints n_eff or ESS. B2 REJECTED with `R-SCHEMA … ('se_clust' was unexpected)`.
           `se_clust` occurs 0 times in `tools/validate.py` and B2 shows the schema refuses it, so no
           report can carry the input and no rule looks for it: nothing derives an effective size
           from a published SE at any rung. Separately — and this line is our arithmetic, not the
           validator's — applying §3 to a real release's printed intervals gives ESS > N on 13 of 13
           policies (ESS/N 1.19–1.27, transcription sha256 in
           `readings/data/phail-table3-2026-12-10.json`).
Why wrong: a report that supplies Rung B's own inputs is rejected, its only added input has no field,
           and the level therefore has no path; the condition, were the path built, would also admit
           a posterior interval and return an arithmetically impossible effective size.

# Rung B is declared, unreachable, and — were it reachable — unguarded

*An ATTACK issue body, in `ATTACK.md`'s six-line template. Title:
`ATTACK: clause spec/rungs.md §3 (rung B inputs, and the rung nobody can enter)`.
Editor-authored, not a branch-(b) external review: it attacks the standard, not a third party.
The probe is `python3 tools/probe_rung_b.py`; the reader-facing companion is
`readings/phail-rung-b-audit.md`. Per `ATTACK.md`, the issue is the status — this file is the body.*

---

## 0. Two findings, one decision

This issue began as a question about an input condition and turned into a question about whether the
level exists. Both are recorded, in the order the probe produced them, because they have different
repairs and only one of them can be settled without a schema release.

- **Finding A — the level is unreachable.** A report that declares Rung B and supplies exactly the
  three inputs §3 names is rejected, and the number Rung B exists to produce is never computed. This
  is issue #1's pattern one level up: a clause whose only legal channel is closed. Measured, below.
- **Finding B — the condition admits a wrong estimator.** If the path were built as written, a
  release whose interval is a *posterior* would pass the condition and be handed an effective size
  larger than its own trial count. Measured on a real release, below, and labelled as what it is:
  our arithmetic, not the validator's output.

Finding A decides whether Finding B is urgent or latent. It is the first thing a reader should
check, and it is why this issue carries a probe rather than an argument.

## 1. The exhibit, as a command

```console
$ python3 tools/probe_rung_b.py
```

Both probes are `examples/rung-c/report.json` with two fields changed, so that what the validator says
is about the rung and not about the rest of the report. Probe B1 is a report at Rung B with
`N = k = 263`, `se_basis = "cluster"`, one cell at rate 0.956, and **no cluster table** — the three
inputs §3 lists, and nothing else. Probe B2 is the same report plus the standard error the rung is
built on, `se_clust = 0.01148` (= (0.978 − 0.933)/2/1.96).

```console
$ python3 tools/validate.py /tmp/probe_b1.json
REJECTED  Example benchmark (illustrative, not a real release)  rung B
  [       fail] ERS-2 R-2.3  no cluster table with at least two clusters: rho cannot be recomputed at this rung
  [   attested] ERS-3 R-3.4  attested by Fixture Maintainer (benchmark maintainer) on 2026-11-01
  [   attested] ERS-5 R-5.3  attested by Fixture Maintainer on 2026-12-06
  [   attested] ERS-6 R-6.6  attested by Fixture Maintainer
  [   attested] ERS-7 R-7.4  attested by Fixture Maintainer
  [    vacuous] ERS-11 R-11.0  no judges declared: no automated judgement, so no calibration is owed
  [    vacuous] ERS-12 R-12.0  no planner declared: a release that does not plan owes no search accounting
  [    vacuous] ERS-13 R-13.0  no stability block declared: no seed dispersion is claimed
  6 passed, 4 attested, 0 warnings, 1 not satisfied, 3 vacuous
  blocking clauses: ERS-2

$ python3 tools/validate.py /tmp/probe_b2.json
REJECTED  Example benchmark (illustrative, not a real release)  rung B
  [       fail] ERS-2 R-SCHEMA  schema violation at correlation: Additional properties are not allowed ('se_clust' was unexpected)
  [       fail] ERS-2 R-2.3  no cluster table with at least two clusters: rho cannot be recomputed at this rung
  …
```

`python3 tools/probe_rung_b.py --check` asserts five things and is wired into CI, because a finding
a later edit can quietly falsify is not a finding:

```
  ok   B1 is REJECTED at rung B
  ok   B1 blocks on ERS-2 R-2.3
  ok   B1 computes no effective size
  ok   B2 rejects the standard error field
  ok   the field rung B names is refused by the schema and unread by the validator
```

**The exhibit proves three different things at three different levels, and the issue is only readable
if each is labelled.** A reader who takes any one of them for all three has been told that the
validator fails a test it never runs.

| # | claim | level | evidence | what it does **not** prove |
|---|---|---|---|---|
| A | a report with §3's inputs cannot pass | implementation | `probe_rung_b.py`, B1 → `R-2.3` | nothing about a posterior interval; B1's inputs are the ones §3 asks for |
| B | the schema cannot hold the one input §3 adds | schema | `probe_rung_b.py`, B2 → `R-SCHEMA` | nothing about what the formula would do if the field existed |
| B′ | a posterior interval yields `ESS > N` | formula, on a real release | `phail_audit.py --check`, 13 rows, transcription hash | nothing about the validator as a computation — that gap is closed only for the field §3 names, and only by the conjunction in the next paragraph |

B′ is the one that needs saying out loud, because it is the one a reader will assume the tool measured.
It did not — and the reason has to be stated as a conjunction, because neither half carries it. A name
absent from the source could be computed under an alias (`se`, `clustered_se`, a constructed key); a
schema that refuses a field says nothing about the rules. Together they close the field §3 names: B2
shows the schema refuses `se_clust`, so no report can supply it, and the source never reads that name,
so no rule looks for it. They do **not** close the wider sentence "no code path derives an effective
size from a published standard error" — a schema that admitted `correlation.se` and a validator that
read it would pass both halves and falsify that sentence, and nothing we ran tests the premise that
would rule it out, namely that `se_clust` is the only field able to carry the input. The fifth
assertion therefore carries the narrow claim, which is the width of its evidence and all Finding B
needs: §3 names one field, that field is refused and unread, so the path §3 describes does not exist
in this validator today. The general sentence would be a stronger finding than the exhibit supports,
and that is exactly the error this section exists to avoid. So
the honest form of Finding B is *"were the path built as §3 writes it, this input would be admitted
and this number returned"* — a sentence about a clause, with a real release as the witness, and not a
report of a failed check. An issue that presented B′ as a validator failure would be the defect it is
describing, one level up.

## 2. Finding A: the level has no path

§3 says Rung B's inputs are a rate, **its cluster-robust standard error**, `k`, and `n`. A release
with those four things and no per-cluster counts is exactly the release Rung B was written for: it
has a standard error and not a cluster table.

The validator does not walk that path:

1. **`R-2.3` blocks it.** ERS-2 requires `rho` to be recomputable, and recomputing `rho` needs a
   cluster table with at least two clusters — Rung A-'s artifact. Every rung above the floor silently
   inherits A-'s artifact requirement, so Rung B is a strict subset of A- with no route of its own.
   `spec/rungs.md` §2 and ERS-4's `R-4.7` treat the cluster table as the thing A- adds; `R-2.3`
   contradicts them.
2. **The standard error has no field.** Probe B2 shows `correlation.se_clust` is not in the schema,
   and `correlation` is `additionalProperties: false`. Rung B's only added input cannot be written
   down: the schema can express a *basis* (`se_basis: cluster`) but not the number. A validator
   cannot check a quantity it cannot receive.
3. **No report in this tree has ever claimed Rung B.** `grep -r '"claimed": "B"' tests examples`
   returns nothing. The level has been in the spec since the draft series and has never been
   exercised, which is how two independent obstructions survived five deposited versions.

Point 1 alone makes the level unreachable; point 2 means reaching it is a schema change and not a
code change. That is the repair-cost fact a disposition needs, and the reason the fix cannot ride a
patch release.

## 3. Finding B: the condition admits a posterior interval

Take the level as written and reachable. §3's output is `SE_ind = sqrt(p̂(1-p̂)/n)`,
`ESS = n (SE_ind/SE_clust)²`, and §3's own "what it cannot certify" paragraph anticipates one failure
mode — an independent-trials SE, which returns `n` and looks silent. It does not anticipate the
opposite direction.

Applied to PhAIL's Table 3 (arXiv:2612.16633v1, 13 policies, printed calibrated rate and printed 95 %
interval, `SE_clust` = half-width/1.96, `n` = printed `Runs`):

| policy | N | SE_ind | SE_pub | ESS | ESS/N |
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

Serialised in `readings/data/phail-ess.csv`; reproducible with `python3 tools/phail_audit.py`.

`deff >= 1` by construction and `n_eff = N/deff`, so **`n_eff <= N` is structural**. Thirteen of
thirteen rows exceed it. The cause is not rounding: PhAIL's interval is a delta-method posterior over
`R_p`, a shrunk catalogue mean over 266 task effects, while `N_p` is a count of judged episodes.
Shrinkage borrows information, so the posterior SD is legitimately narrower than the binomial SE of
`N` trials. Dividing one by the other is a category error — the same estimand-specificity error
ERS-1 forbids when a report makes it, and §3's input condition permits when a reader makes it.

**This table is our arithmetic, not the validator's output.** No rule in `tools/validate.py` computes
`ESS` from a published SE — B1's third assertion is precisely that no such number is printed.
Finding B is therefore a defect of the *condition*, latent behind Finding A, and any repair that
builds the path without constraining its input imports the defect at the same moment.

## 4. Repair: four input conditions, and a guard at every rung

Replace §3's single input clause with four, and add one structural assertion in code:

1. The standard error is a **design-based variance estimate of the reported rate** — same estimand,
   same population, same weighting.
2. Both are computed on the **same `n`**.
3. `k` is **declared**, and `k >= 2`.
4. The resulting `n_eff` satisfies **`k <= n_eff <= N`**.

A read that fails (4) has not estimated an effective size and must not print one; a read that fails
(1) is not identified at all, and the honest output is "not computable under this clause" rather than
a number. Plus the guard: **the range check is evaluated at every rung**, because a report can reach
`n_eff` through `rho`, through a published SE, or through a bracket — the same impossibility must
fail in all three.

A posterior interval is not a design-based SE and cannot satisfy (1); that is the point of writing
(1) as a clause about *what the number is*, not about its name.

`examples/phail/README.md` records that release as `out-of-ladder`, and the validator's `R-SCHEMA`
failure on that value quotes back a *third* gap: there is no legal slot in which a release can say
"not on your ladder". That failure is **not** evidence for the condition above — it is evidence for
the decision §5 leaves open, and it is cited there for that purpose only. Reading it as proof that
rung B accepts a posterior SE would be attributing to the enum what only the formula shows.

## 5. What this issue does not decide

Which rung a model-based release belongs to — a fifth level, an explicit `out-of-ladder`
declaration, or a declared "not identified" state — is **not** settled here. It is the same decision
as #7's Q1/Q3 and #3's extension mechanism: what the standard says when its own object does not
exist. Three faces of one decision, decided once, not per issue. This issue supplies the exhibit that
decision needs and stops there.

## 6. Two sentences that must stay in the issue

**PhAIL has done nothing wrong.** Its interval is correct for its own estimand; shrinkage is what
makes it narrower than a binomial SE, and narrower is not cheating. The target is EEO-ERS §3, not
phail.ai. Without this sentence the issue reads as an attack on a third party, which crosses the
reading layer's boundary.

**This is the standard's first evidence from a release it did not generate.** `tools/whatif_triggers.py
--corpus` reports that 0 of 6 accepted reports would change, and all 32 reports in this tree come
from one generator, so every migration-cost estimate in this repository is untested outside it. This
issue is the first data point on the other side of that line: a real, externally produced release
whose artifacts the standard cannot read, found by reading a published table rather than by running
anything.
