# A worked conformance report

The validator is not the barrier; writing the first `report.json` is. This directory is the file
to copy: one accepted Rung C report, one deliberately broken copy of it, and the commands that show
what each produces.

```
$ python3 tools/validate.py examples/rung-c/report.json
ACCEPTED  Example benchmark (illustrative, not a real release)  rung C
  7 passed, 4 attested, 0 warnings, 0 not satisfied

$ python3 tools/validate.py examples/rung-c/report-broken.json
REJECTED  ...  rung C
  [       fail] ERS-2 R-2.1  floor interval [3840, 3840] is not [k, N] = [1, 3840]
  blocking clauses: ERS-2
```

Exit codes: `0` ACCEPTED, `1` REJECTED, `2` the report could not be read or the check could not run.
The broken copy differs from the accepted one in a single field — `correlation.floor_interval` is
`[N, N]` instead of `[k, N]`, which is the "k is a ceiling" reading `spec/rungs.md` §4 forbids. Put
the field back and the same file passes.

## The numbers are illustrative, and the report says so

`report.benchmark` reads `Example benchmark (illustrative, not a real release)`, the commit is zeros
and the attestation evidence links point at `example.org`. Nothing here is a claim about a real
benchmark; what is real is the shape — every field the schema requires, at Rung C, accepted by the
same validator a real release runs.

The numbers come from `tests/fixture/generate.py`, the deterministic generator behind the golden
cases, so the example cannot drift from what the validator accepts without `tests/run_fixture.sh`
noticing.

## Four worked readings

`examples/reading-public-numbers.md` reads published numbers without measuring anything, in four
cases: the VLA benchmark audit whose fixes reverse a ranking (arXiv:2609.37771 — the nearest neighbour
in kind, because the defect is in the success checker, not the statistics); a leaderboard whose `k`
and `N` are not printed (`examples/leaderboard/`, checked by `tools/leaderboard_gap.py`); two audits
of agent boards that a reader can verify from the published record (arXiv:2611.04399, arXiv:2612.00693
with the selection-cost theory underneath it, arXiv:2612.36344); and the five reporting templates the
claim has to distinguish itself from. Each says what the numbers support and where the claim stops,
and none of them assigns a rung.

## Writing your own

1. Copy `examples/rung-c/report.json` and replace `report` (benchmark, release id, date, commit), the
   `triple` (what a trial is, what a cluster is, what the cell is), `units` (`N`, `k`, your cells)
   and `correlation.floor_interval`, which at Rung C must be exactly `[k, N]`.
2. At Rung C nothing finer than `k` and `N` is required, and nothing finer may be *claimed*: a
   budget or a sample-size recommendation computed from `k` is a rejection (`R-9.3`), because a
   budget built on a floor cannot fail.
3. Higher rungs ask for more artifacts — A- for per-cluster counts, A for per-trial rows with
   timestamps, B for a rate and its cluster-robust SE. `spec/rungs.md` lists the inputs of each; the
   schema accepts any of them and the validator recomputes what the rung promises.
4. Run `python3 tools/validate.py your_report.json`. A rejection names the clause and the rule; that
   is the useful part, and it is what the draft period is for. Then open an issue
   `registry: <name> <version>` as `registry.md` asks.
