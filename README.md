# EEO-ERS — Reporting Standard for Real-Robot VLA Benchmarks

**Status: released, 1.0.2** on 2026-12-29 · the draft series is closed, and 1.0.0 changes no clause, rule, schema or acceptance set · deposited: 1.0.0, DOI 10.5281/zenodo.25611959 · deposit pending for 1.0.2: the version DOI is recorded in `registry.md` by the deposit commit, and until then a report should cite the release as 1.0.2 without a DOI· deposited: 1.0.1, DOI 10.5281/zenodo.25683788· before it 0.11.0-draft, DOI 10.5281/zenodo.25541158 (concept 10.5281/zenodo.24982254); before it 0.10.2-draft, DOI 10.5281/zenodo.25524946, 0.10.1-draft, DOI 10.5281/zenodo.25508145, and 0.10.0-draft, DOI 10.5281/zenodo.25322878. 0.10.2 is a normative change — ERS-13 computes its bounds at the effective size — so a report that printed them at the operation count conforms to 0.10.1. 0.11.0 is a minor version: the schema is closed by rule, so fifteen objects no longer accept keys the standard does not name; the impacted objects and a probe for each are in `spec/closure-impact.md`, and no recomputed number moves.

A benchmark reports a number of trials. A reader supplies a binomial standard error. Both
are usually wrong: the trials nest, the nesting is not published, and the standard error
assumes an independence the run never had. This repository holds the reporting standard
that closes that gap — thirteen clauses, a compliance ladder, a JSON schema and a validator
that recomputes what can be recomputed and refuses to pretend about the rest.

**Have a benchmark number to recompute.** Submit one row per cell: the success count `k` and
trial count `n`, broken out by task and setting; per-rollout records and timestamps are welcome,
not required. The readout returns what those numbers support: recomputable intervals, the cluster
structure, and how many more tasks a still-unresolved difference would need. Worked examples are
the phail slice in `readings/` and the RoboTwin 2.0 separation readout in the EEO-Archive
findings (a measured instance that receives its own version DOI at the Archive deposit); the clauses are in `spec/ERS.md`,
the checker in `tools/validate.py`.

**Attack it, do not just read it.** `ATTACK.md` is the standing invitation: what counts as an
attack, what happens to one, and where the soft spots already are. A standard published for comment
should be cheaper to refute than to ignore.

**Conformance target.** One published benchmark report. A leaderboard, a model card or a
dataset may cite a conforming report; it cannot itself conform (see *Status of this
document* in `spec/ERS.md`).

**The standard is normative here.** The technical report it grew out of — *From Trial
Counts to Evidence* (EEO, revision 7.2) — is the rationale: it measures what the clauses
cost on a real benchmark. You do not need to read it to apply the standard, and that is a
requirement, not a courtesy (see `rationale.md` for why).

## What is here

| Path | Contents |
|---|---|
| `spec/ERS.md` | the thirteen clauses, ERS-1 … ERS-13: requirement, fields, verification method, rungs |
| `spec/ERS.md` §ERS-11 … §ERS-13 | the 0.10 extension: automated judges, world-model planners, seed dispersion — conditional, applied only when the release makes the claim |
| `spec/terms.md` | ERS-0: trial unit, episode, cell, cluster, stratum, estimand, clock, booking, rung, verification state |
| `spec/rungs.md` | the compliance ladder A / A- / B / C, and the two rules that keep Rung C honest |
| `spec/annex-A.md` | every formula the clauses refer to, normative: ICC(1), mean squares, deff, n_eff, ESS, bootstrap, pooling, Type-I resolution and attainable maximum |
| `spec/matrix.md` | clause × rung matrix, generated from `schema/clauses.json` |
| `schema/ers-report.schema.json` | JSON Schema for the conformance report a benchmark publishes |
| `schema/clauses.json` | machine-readable clause table: the single source for the matrix and the validator |
| `tools/validate.py` | the validator: schema, recomputation, attestation and declaration checks |
| `examples/` | a worked conformance report to copy: one accepted, one broken in a single field |
| `tools/gen_matrix.py` | regenerates `spec/matrix.md` |
| `tools/gen_status.py` | derives `STATUS.md` from `status.json`; refuses a self claim marked external and a review nobody dispositioned |
| `tests/run_fixture.sh` | self-test over the golden releases; it prints how many are accepted, how many rejected, and which clause blocks each rejection |
| `registry.md` | adoptions and implementations, in a markdown table — no platform, no database |
| `STATUS.md` | ERS-0 §0.9 status: eligibility derived from `status.json` (§0.9(a)/(b)), election signed — generated, never typed |
| `rationale.md` | informative: why each clause exists, with links into the technical report |
| `CHANGELOG.md` | every change, clause by clause |

## Quick start

```bash
git clone https://github.com/Embodied-Evaluation-Observatory/EEO-ERS.git
cd EEO-ERS
python3 tools/validate.py examples/rung-c/report.json   # ACCEPTED, a report to copy
python3 tools/validate.py path/to/your/report.json      # ACCEPTED / REJECTED + reasons
bash tests/run_fixture.sh                               # the standard's own self-test
```

The validator needs Python 3.10+ and `jsonschema`; nothing else. It exits 0 on
`ACCEPTED`, 1 on `REJECTED`, 2 when the report cannot be read.

## Conforming in three steps

1. **Write the report.** `python3 tools/init_report.py --rung C --cells cells.csv --name "…" \
   --url … --release-id … --release-date … --commit … --out report.json` writes the Rung C skeleton
   (`--rung` accepts C only, and says so) from the only two numbers that rung is built on, `k` and
   `N` (one row per cell). The tool writes structure,
   not evidence: no hash, no date, no plausible number, and no default for a release's identity —
   a skeleton that named itself would be the defect this standard exists to catch.
   `python3 tools/init_report.py --check report.json` prints what is still empty, clause and rule by
   clause and rule, and prints the clauses the file leaves vacuous. The fields themselves are the
   clauses: `triple` is ERS-1, `correlation` is ERS-2, `attestations` carry ERS-3/5/6/7, `clusters`
   is the table ERS-2 recomputes from. Rung C is where the tool starts because every rung above it
   needs artifacts, and a tool cannot invent an artifact. `validate.py --table` prints the row tally
   per clause, generated from the findings, so a document quoting it does not type the numbers.
   `tools/whatif_triggers.py --report
   report.json` answers the neighbouring question — would this report still pass if an absent
   `claims_tests` or `annotation` stopped satisfying ERS-6/ERS-7 — without changing the schema.
2. **Declare a rung you can actually reach.** A, A-, B or C (`spec/rungs.md`). A benchmark
   that publishes a per-task success rate *with its trial count* is at **A-**: for a
   binary outcome the per-cluster counts already pin the intraclass correlation exactly,
   and that is the rung most leaderboards can reach without releasing rows. A benchmark
   that publishes a rate with no trial count and no cluster count is at **C**, and is still
   compliant: at C, every clause except the two conditional ones still applies in full or
   in floor form, and none of them needs a per-cell row. The exact count and list are
   generated into `spec/matrix.md` (`tools/gen_matrix.py`), never typed into prose — the
   earlier draft of that file contradicted its own table by doing exactly that.
3. **Run the validator before you publish.** A REJECTED verdict lists the clause and the
   rule; the golden cases — <!--counts:accepted-->5<!--/counts:accepted--> accepted, <!--counts:rejected-->25<!--/counts:rejected--> rejected — show what each verdict looks like.

## Three verification states, not one

| State | Clauses | What the validator does | What the reader does |
|---|---|---|---|
| verified | ERS-2, 4, 8, 9 | recomputes from the released artifacts, or checks them mechanically | nothing: the check is in the artifact |
| attested | ERS-3, 5, 6, 7 | checks signer, date, evidence link, and field shape | reads the evidence |
| declared | ERS-1, 10 | checks completeness | nothing |

A fourth label is not a fourth state. When the claim that triggers a conditional clause is
absent, the clause is printed as `vacuous` and counted apart from `passed` — at Rung C that is all
five conditional clauses: ERS-6 (no significance claimed), ERS-7 (no annotation quality reported),
ERS-11 (no judges), ERS-12 (no planner), ERS-13 (no seed dispersion). The count of conditional
clauses is generated into `spec/matrix.md`; it is not typed here. The standard
treats an absent claim as satisfying its conditional clauses, and says so under Known
limitations; what changed is only that a reader can now see which clauses were met and which
were never touched. A blank section that reads as complete is the template failure mode, and
it is not one this validator reproduces in its own output.

A pre-registration cannot be inferred from a results table and a seed cannot prove it was
fixed before the run. Collapsing those into "verified" would let `validate.py` do nothing
but spelling, which is why the distinction is in ERS-0 §0.3 rather than in a footnote.

## Scope

In scope: how a real-robot VLA benchmark reports a success rate, its clustering, its
effective sample size, its null calibration, its provenance and its version. Out of scope:
whether a policy is capable, safe or reproducible; whether a benchmark is worth running;
and any claim about a system that a benchmark did not measure. A compliant report is an
auditable report, not a good one, and an A-level report is not a better benchmark than a
C-level one.

## Adoption

`registry.md` lists adoptions and implementations. Its `status` column is the only place a claim
about adoption is made: `reference implementation` for this repository's fixture, `partial`,
`complete`. Invitations are not recorded publicly.

## Versioning

The draft series closed at 1.0.0 on 2026-12-25, under the §0.9 condition derived from claims on
the record — branch B, a substantive public review that was dispositioned; `STATUS.md` carries
the derivation and the signed election. Clause numbering is permanent: `ERS-7` is `ERS-7` in
every future version, retired clauses keep their number and move to `spec/retired/`. Releases
are tagged plain semver `v1.0.0`, `v1.0.1`, `v1.0.2`, … and each tag gets its own Zenodo DOI;
the concept DOI resolves to the latest.

## Licensing

Two licences, two files, because the two things being licensed are different:

- **Text, schema and data** (this standard, the terms, the matrix, the example reports):
  CC BY 4.0 — see `LICENSE-CC-BY-4.0.txt`.
- **Code** (`tools/`, `tests/`): Apache-2.0 — see `LICENSE-APACHE-2.0.txt`.

Attribution should name the standard and its version, e.g. "reported under EEO-ERS
1.0.2 (CC BY 4.0)".

## Citation

`CITATION.cff` carries the preferred form. Cite the concept DOI for the standard as a
whole, and the version DOI for the bytes you followed:

> Embodied Evaluation Observatory. *EEO-ERS: Reporting Standard for Real-Robot VLA
> Benchmarks*, version 1.0.2, 2026. https://doi.org/10.5281/zenodo.24982254
> (concept DOI; the 1.0.2 version DOI will be recorded in `registry.md` when the deposit lands).
> github.com/Embodied-Evaluation-Observatory/EEO-ERS

Companion rationale: *From Trial Counts to Evidence: Effective Sample Sizes and a
Reporting Standard for Real-Robot VLA Benchmarks*, EEO technical report, revision 7.2,
2026 (arXiv identifier to be added on posting).
