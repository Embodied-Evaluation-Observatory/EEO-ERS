# Rationale — why the clauses are what they are

**Status: informative.** Nothing in this file is normative. If it disagrees with `spec/`,
`spec/` wins; this file exists so a reader can see what each clause cost to learn.

The standard was extracted from a measurement, not from a principle. Every clause below
names the measurement that made it necessary, and each one links to the section of the
technical report where that measurement is reported:

> **EEO-1** Embodied Evaluation Observatory. *From Trial Counts to Evidence: Effective
> Sample Sizes and a Reporting Standard for Real-Robot VLA Benchmarks*, technical report,
> revision 7.4, 2026. Measurements on PhAIL v1.0. arXiv identifier added on posting; the
> repository is `EEO-PhAIL-paper`.

The dependency runs one way. The report motivates the clauses; the clauses do not require
the report. A benchmark can conform without reading a single page of it, which is the whole
point of writing the standard down separately — a standard whose normative content lives in
someone else's paper is a standard you have to cite before you can obey.

Worked measurements sit outside this repository: the RoboTwin 2.0 separation readout, with
its derived tables, generator and console, is deposited as an EEO-Archive finding with its
own version DOI. This standard cites that Archive exhibit by DOI; it does not ship the
instance, so the standard's version DOI pins the clauses, not a particular measured dataset.

## ERS-1 — the triple

One release of 594 episodes supports four different intraclass correlations depending on
which unit is the trial and which is the cluster: 0.66–0.71 on raw inter-operation time,
0.284 on the interval-level binary outcome, 0.198 on the item-level one, 0.080 when cells
are treated as clusters (EEO-1 §3.3, Table 3). Four numbers, one dataset, no defect in any
of them. A rate quoted without its triple is not comparable with anything, including with
another rate from the same release — so the clause asks for the triple before it asks for
the number.

## ERS-2 — the effective-size column

This is the clause with a number attached. On the item clock, 30 operations per cell buy
between 5 and 19 effective episodes depending on the reading; the cell-level reading says
240 operations at `deff = 2.4` carry 100 (EEO-1 §4.1, Table 1). The column is the
recommendation, and the only one that changes how a leaderboard is read rather than how it
is formatted.

Two things it must not do, both learned the hard way in review: `n_eff` is `N/deff`, never
`J/deff` (a unit error that survived several drafts because every intermediate number
looked plausible), and where `ρ` is unknown the floor `k` is a *floor*, never a ceiling —
`n_eff ∈ [k, N]`, because `n_eff → k` as `ρ → 1` (`spec/rungs.md` §4). The second error was
in the report before it was in the standard.

## ERS-3 — pre-registration

An unregistered cohort rule reorders a leaderboard without any number being wrong: the
same data, a different set of cells, a different ranking. The report records the
demonstration (§4.1), and the clause follows from it. The verification state is attested
because the fact being claimed — that the rule existed before the results — is not in the
data and never will be. A standard that pretended to verify it would be lying politely.

## ERS-4 — artifacts

The rung structure (`spec/rungs.md`) is this clause made operational. It exists because
"publish your data" is not specific enough to act on, while "publish per-cluster counts,
which are enough" is. Counts are the cheap artifact: for a binary outcome they pin the
within-cluster mean square exactly (Annex A §A.2), so `ρ` is identified without a single
timestamp. Timestamps are the expensive artifact and they buy the clock, not the
correlation — which is why Rung A- was separated out instead of being called
"A, if rows ship" (EEO-1 §5.1).

## ERS-5 — recomputation

A number that cannot be recomputed is an anecdote with a decimal point. The report's own
partial reproduction is the argument: at 30 episodes per cell its binary test detects 61 %
and 56 % of model pairs where the published figure is 55 % and 66 %, and the macro-KS
detects 68 % against 90 % — ordering survives, levels do not (EEO-1 §6). Publishing the
tolerance is what makes that a result rather than an embarrassment.

## ERS-6 — null calibration

A `p`-grid caps the attainable Type-I rate: with `B = 50` and `p = (1+#)/(B+1)`, the
smallest reportable `p` is 0.039, so a test can never reject at `α = 0.05` more often than
that grid allows, and a table that reports 0.05 is reporting an artefact (EEO-1 §4.5,
Table 7). The clause fixes `B ≥ 999` and asks for the resolution to be printed beside the
rate, because a calibration table without its resolution cannot be read.

## ERS-7 — annotation provenance

Rates derived from a classifier and rates derived from manual review are different objects.
So are two analyses of the same episodes when cluster size is an outcome rather than a
design choice: on the interval clock, successful episodes carry 8.3 intervals against 5.6
for failures, and the size-weighted and equal-weighted estimates are 0.284 and 0.206 —
`deff` 5.06 against 3.38 at `J = 8` in the cell where they differ most (EEO-1 §4.3,
Table 4). Both are correct answers to different questions, so the clause asks for both.

## ERS-8 — degenerate cells

A cell with zero successes contributes nothing to `MSW` and everything to `MSB` confusion;
dropping it silently changes the headline. The report's own two floor-limited strata show
the safe handling: flag, keep, and say what dropping would move (EEO-1 §3.2).

## ERS-9 — the rung

The ladder is the standard's answer to "most benchmarks cannot measure `ρ`". Its most
delicate rule is the one about not spending the floor: a budget built on `k` cannot fail,
therefore cannot be checked, and therefore is not a design. Design uses an estimate and its
envelope; reporting uses whatever the artifacts support. The report states the same rule in
§4.1 and then breaks it once, deliberately, to show what it costs.

## ERS-10 — versioning

A standard that asks benchmarks to pin commits and date their pre-registrations has to pin
and date itself. Clause numbers are permanent for the same reason commit hashes are:
someone will cite `ERS-2` in an issue, and that citation has to keep meaning what it meant.

## What was deliberately left out

- **A required estimator.** The clauses name `ICC(1)` as the default and allow another one
  if its formula is printed. Fixing one estimator would make the standard a method paper.
- **A required leaderboard format.** ERS-2 asks for a column, not a layout; layouts rot
  faster than standards.
- **Reproducibility certification.** ERS-5 asks for the pins and the tolerance, not for a
  certificate. Certification is a different institution's job.
- **A quality threshold.** No clause can fail a benchmark for being weak; they can only
  fail it for being opaque.
