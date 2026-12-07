# Changelog — EEO-ERS

Clause numbers are permanent. Every entry names the clause IDs it touches, so a reader
citing `ERS-2` can find every change that clause ever had. The 0.9 series is a draft;
amendments are made in place only while the series is draft, and each one is recorded here
against its clause.

## 0.9.0-draft — 2026-12-07

First public draft, extracted from Appendix A of the technical report and made
self-sufficient. Ten clauses, four rungs, three verification states, one validator, four
golden rejections.

### What was added relative to the report's Appendix A

- **ERS-0 (new).** Terms are normative: trial unit, operation, episode, cell, cluster,
  stratum, triple, clock, booking, rung, verification state, certified floor, envelope.
  Appendix A assumed these; a standard cannot. The cell/cluster distinction in particular
  is the one that most level errors in this area turn on, so it is defined before it is used
  (ERS-0 §0.1).
- **Rung A- (new).** Appendix A's ladder had three rungs and put RoboTwin at "A, if rows ship".
  Both were wrong in the same direction: per-cluster counts identify `ρ` exactly for a
  binary outcome, because `MSW` is pinned by the rates (Annex A §A.2), so the rung between
  B and A is a real rung and not a conditional claim. ERS-9 and `spec/rungs.md` §2 carry it.
- **Verification states (new).** Verified / attested / declared, assigned per clause
  (ERS-0 §0.3). Without them a validator can only spell-check, and the standard degrades
  into marketing.
- **Clause × rung matrix (new).** `spec/matrix.md`, generated from `schema/clauses.json`.
- **Schema and validator (new).** `schema/ers-report.schema.json`, `tools/validate.py`.
- **Numbering (new).** `ERS-1 … ERS-10`, permanent (ERS-10).

### Corrections carried over from the report's revision 7.1/7.2

- **ERS-2, ERS-9.** The floor direction is `n_eff ∈ [k, N]`, not `n_eff ≤ k`: `k` is the
  bottom of the interval, since `n_eff → k` as `ρ → 1`. The report had this backwards
  through revision 7.0; the standard states the corrected form and the validator rejects a
  Rung C report that prints a point estimate (`R-2.2`, `R-2.2b`).
- **ERS-2.** `n_eff = N/deff`, never `J/deff`. The validator catches the unit error by
  computing both and rejecting when the reported value matches the wrong one (`R-2.10`).
- **ERS-2.** Pooling rule must be named: variance ratio or Fisher-z average. They are
  different estimands, and the report itself uses one and prints the other as a cross-check.
- **ERS-9.** A Rung C report that spends the certified floor on a budget is rejected
  (`R-9.3`). This is the error the report diagnoses in §4.4 and in its own revision 7.0,
  and it is the one golden case that exists to keep it from coming back.
- **ERS-6.** `B ≥ 999` and the attainable resolution printed beside every Type-I rate,
  because a coarser grid caps the rate and turns a calibration into an artefact.

### Deliberately not included

No required estimator beyond the default, no required leaderboard layout, no
reproducibility certification, no quality threshold. See `rationale.md` §"What was
deliberately left out".

## Known limitations of this draft

- The validator checks the *shape* of an attestation, never its truth. A benchmark can
  attest falsely and still pass; the reader's check is the evidence link, and the standard
  says so instead of implying otherwise.
- `R-4.x` requires artifacts as CSV or JSON at a declared path; a release that serves
  artifacts over an API is not yet accommodated.
- The matrix treats "conditional" cells as satisfied when the corresponding claim is absent.
  A report that claims p-values and omits the table fails; a report that claims none passes.
  This is intentional, and it is the clause most likely to be argued with in review.
