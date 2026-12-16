# Registry — adoptions and implementations

A markdown table, on purpose. A registry that needs a database needs an operator, and this
standard has one editor and a validator. Every claim in the `status` column is
distinguishable from every other: `not invited yet` means the release is in scope and has
not been contacted, `pending` means invited and not yet answered, `partial` means fewer than
ten clauses are published, `complete` means a release carries all ten clauses at its declared
rung. Anything else belongs in the notes. Invitations are sent by mail, one recipient at a
time; this registry records outcomes, not intentions, so the `Clauses reported` cell reads
`asking for` until a release actually reports them.

## Releases

| Benchmark / project | Version | Rung declared | Clauses reported | Status | Evidence |
|---|---|---|---|---|---|
| EEO-ERS fixture (synthetic) | 0.9.1-draft | A | 1–10 | reference implementation, not a benchmark | `tests/golden/accepted/report.json` |
| PhAIL v1.0 | — | A (artifacts already sufficient) | asking for: 2, 6 | pending, invited 2026-12-09 | `github.com/Positronic-Robotics/phail-paper` |
| EEO-Archive public-eval tables | 2026-12-07 | C | 1, 8, 9 | partial, by design | `archive/2026-12-07.json` in EEO-Archive |
| RoboTwin 2.0 | arXiv 2506.18088v2 | A- (per-cluster counts) | asking for: 2, 4, 9 | not invited yet | `arxiv.org/abs/2506.18088` |
| RoboDojo-RealEval | arXiv 2607.04434 | C (structural floor) | asking for: 6 | not invited yet | `arxiv.org/abs/2607.04434` |

## Deposits

| Version | Version DOI | Concept DOI | Bytes |
|---|---|---|---|
| 0.9.1-draft | `10.5281/zenodo.24982255` | `10.5281/zenodo.24982254` | tag archive, sha256 `585c8cce4e819cc829aa2cafb8ac573d602e198ec71ccedc8a09170d7837effc` |

## Implementations of the validator

| Implementation | Language | Checks | Status |
|---|---|---|---|
| `tools/validate.py` (this repository) | Python 3.10+ | all ten clauses; nine golden cases (two accepted, seven rejected) | reference |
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
