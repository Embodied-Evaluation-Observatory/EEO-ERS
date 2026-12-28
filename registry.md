# Registry — adoptions and implementations

A markdown table, on purpose. A registry that needs a database needs an operator, and this
standard has one editor and a validator. This registry records adoptions and implementations,
not invitations. A release appears here when it publishes EEO-ERS clauses at a declared rung,
with evidence a reader can open. The `status` column has three values: `reference
implementation` for our own fixture, which is not a benchmark; `partial` when fewer than the full
clause set is published at the declared rung; `complete` when a release carries all ten. `partial,
by design` marks a release that publishes a subset deliberately and says so. A release that has
been contacted but has adopted nothing is not listed.

Absence is not a verdict: the measurements this project makes on a release's artifacts are
findings about the artifacts, published in the technical report, not a status in this registry.
Nothing here is recorded about correspondence, and no row is kept as a record of a decision not
to adopt.

## Releases

| Benchmark / project | Version | Rung declared | Clauses reported | Status | Evidence |
|---|---|---|---|---|---|
| EEO-ERS fixture (synthetic) | 0.10.0-draft | A | 1–13 | reference implementation, not a benchmark | `tests/golden/accepted/report.json` |
| EEO-Archive public-eval tables | 2026-12-07 | C | 1, 8, 9 | partial, by design | `archive/2026-12-07.json` in EEO-Archive |

## Deposits

| Version | Version DOI | Concept DOI | Archive(s) — file, size, sha256 |
|---|---|---|---|
| 1.0.2 | `10.5281/zenodo.25732434` | `10.5281/zenodo.24982254` | deposit archive `EEO-ERS-1.0.2-codeload.tar.gz`, 1 441 909 B, sha256 `b5ce993096440b6dadf9b8eec51b3f42f1969315b7283a078008193d5aedc4d3`; tag archive `EEO-ERS-1.0.2-codeload.tar.gz`, 1 441 909 B, sha256 `b5ce993096440b6dadf9b8eec51b3f42f1969315b7283a078008193d5aedc4d3`, byte-identical |
| 1.0.1 | `10.5281/zenodo.25683788` | `10.5281/zenodo.24982254` | deposit archive `EEO-ERS-1.0.1-codeload.tar.gz`, 1 425 023 B, sha256 `ff21af18d44ddb5d7f4ad21edff122b348d2d22cb3cfd4f42b364c9821b91917`; tag archive `EEO-ERS-1.0.1-codeload.tar.gz`, 1 425 023 B, sha256 `ff21af18d44ddb5d7f4ad21edff122b348d2d22cb3cfd4f42b364c9821b91917`, byte-identical |
| 1.0.0 | `10.5281/zenodo.25611959` | `10.5281/zenodo.24982254` | deposit archive `EEO-ERS-1.0.0.tar.gz`, 1 384 956 B, sha256 `a8f8ccfa115acafe19e0cb375e05fe346ae648744cefd2514b9a3d33708fbf1b`; tag archive `EEO-ERS-1.0.0.tar.gz`, 1 384 956 B, sha256 `a8f8ccfa115acafe19e0cb375e05fe346ae648744cefd2514b9a3d33708fbf1b`, byte-identical |
| 0.11.0-draft | `10.5281/zenodo.25541158` | `10.5281/zenodo.24982254` | deposit archive `EEO-ERS-0.11.0-draft.tar.gz`, 1 336 197 B, sha256 `ff038a9715368cd57c78343c677914b4d9da59ce9b129d1bcaa3d844884778f4`; tag archive (codeload, refs/tags/v0.11.0-draft), 1 336 215 B, sha256 `b776ca6845ce10fa5be50927da1b0e96ed626a277eb185dc70352307184b6762`, content-identical — 150 files, same per-file sha256 |
| 0.10.2-draft | `10.5281/zenodo.25524946` | `10.5281/zenodo.24982254` | tag archive `EEO-ERS-0.10.2-draft.tar.gz`, sha256 `fd7c229b281b8a3538e8da1e91bbe8c14940e2123680d3b76f300570c09c0344` |
| 0.10.1-draft | `10.5281/zenodo.25508145` | `10.5281/zenodo.24982254` | tag archive `EEO-ERS-0.10.1-draft.tar.gz`, sha256 `31845eb4fa43f6acd6d0635270b2f222b0b3bab59590d9e56405c54ebf14dc3a` |
| 0.10.0-draft | `10.5281/zenodo.25322878` | `10.5281/zenodo.24982254` | tag archive `EEO-ERS-0.10.0-draft.tar.gz`, sha256 `e8862d729147c6adad235cf2072a26a33fe62c4652a1ce5e6d8b4bf4b34546b2` |
| 0.9.1-draft | `10.5281/zenodo.24982255` | `10.5281/zenodo.24982254` | tag archive, sha256 `585c8cce4e819cc829aa2cafb8ac573d602e198ec71ccedc8a09170d7837effc` |

## Implementations of the validator

| Implementation | Language | Checks | Status |
|---|---|---|---|
| `tools/validate.py` (this repository) | Python 3.10+ | all thirteen clauses; <!--counts:golden-->30<!--/counts:golden--> golden cases (<!--counts:accepted-->5<!--/counts:accepted--> accepted, <!--counts:rejected-->25<!--/counts:rejected--> rejected) | reference |
| — | — | — | no third-party implementation yet |

## How to be added

Open an issue titled `registry: <name> <version>` with a link to the release, the declared
rung, and the report JSON if you have one. If your release fails the validator, the
failure is the useful part: it names the clause and the rule, and that is what the draft
period is for. An entry is removed only if the release it points at disappears.

## Why there is no platform

The standard's whole claim is that reporting costs almost nothing and that the expensive
part is the artifact a benchmark already has or does not have. A registry platform would
contradict that claim on the first day. Two tables in a git repository can be reviewed in a
pull request, diffed across versions, and cited by URL — which is all the registry needs to
do.
