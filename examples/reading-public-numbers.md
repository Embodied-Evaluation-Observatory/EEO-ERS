# Reading public numbers: what EEO can say, and what it cannot

This field is not empty, and a page that read as if it were would be the kind of claim this repository
exists to reject. As of 2026-12-24 there are audits of public evaluation artifacts, audits of the
benchmarks those artifacts come from, and reporting templates beside them. The claim below is narrow
on purpose: those are audits and templates, none of them ships a check that returns a verdict on a
submitted report except this repository, and the cases are here to locate that claim — not to
announce a discovery.

## 0. The neighbours, named

**Audits of the benchmarks themselves, in this standard's own domain.** *Faster and Better? Benchmark
Bugs and Design Limitations Distort the Evaluation of Vision-Language-Action Acceleration*
(arXiv:2609.37771, 29 September 2026) audits seven VLA benchmarks — RoboTwin, LIBERO-Plus, VLABench
among them — and reports 22 implementation bugs and 4 design limitations, grouped as task
consistency, initialisation and reproducibility. Its central number is a reversal: on LIBERO-PRO's
Spatial task the baseline's success rate goes from 0.4 % to 53.2 % once bugs are fixed, last place to
first; on a second task the baseline moves from 21 points behind the acceleration methods to 5 ahead.
The paper's own conclusion is the one this repository would endorse — that many reported gains from
acceleration are artifacts of the benchmark rather than improvements in the task — and its object is
the benchmark's code, not a report's numbers. It is beginning to be cited as a cluster: *When the
World Is the Test Suite: Agentic Intelligence for the Physical World* (arXiv:2611.22291) is one of
the works that reads it that way.

**Audits of a board, from the board's own artifacts.** *Silent Instrument Errors Reorder Agent
Leaderboards* (arXiv:2611.04399, 3 November 2026) audits HAL and τ²-bench from published artifacts
alone and finds four instrument errors: a general agent's conversations end in a way that never
triggers grading, so about half its episodes were stored as failures; a cost column counts nested
model calls twice, unevenly across rows; archived trajectories record grader-written actions as agent
actions; and re-grading saved trajectories under a newer evaluator is itself a new measurement, with
one mode check misreading four files and collapsing their scores by 59 to 82 points while printing no
error. The paper states that the HAL maintainers confirmed their three within five weeks.

**What a board would have to publish.** *Can Coding-Agent Leaderboards Tell Whether a Harness
Advantage Is Model-Specific? An Audit of Terminal-Bench and SWE-bench* (arXiv:2612.00693) audits both
boards and finds that no top-20 entry's public record can certify that comparison: 9 of the 17
single-model entries in the Terminal-Bench top 20 and 8 of 13 on SWE-bench Verified lie in a complete
square at all, none of those squares has four submissions within 30 days under matching harness
versions, and every per-task contrast the authors could inspect mixes protocols. The defect sits in
the newest entries — none of the six recent Terminal-Bench single-model entries has a square, against
9 of 11 older ones — and closing it is cheap: five more runs on one board, three on the other, or at
least **28 and 20** for a clean comparison under one protocol, with the task-paired uncertainty
reported rather than assumed away. *How Much of Agent-Benchmark Progress Is Certifiable?*
(arXiv:2612.36344) is the theory underneath that finding, and the closest thing in the literature to
this repository's own position: a reported gain is a gain after selection, selection costs bits, and
the question is which claims survive the charge.

**A publisher that corrected itself.** *SWE-Bench Pro Verified: A Reliable Benchmark for Software
Engineering Agents* (arXiv:2609.08149; Shanghai AI Lab with East China Normal University and Fudan
University; the audit 8 September 2026, reported 17 September) inspected all 731 public instances,
revised 102 and discarded 17, rebuilt the execution environment and re-ran: one model fell 19.29
points, another moved 0.05. 186 pass-to-fail flips, none of them caused by impaired execution; test
scoping, not prose, caused 75 of the 102 defects.

**Reporting templates.** EvalCards (arXiv:2511.21695), Evaluation Cards (arXiv:2606.09809), Audit
Cards, Eval Factsheets, BenchmarkCards — five I could trace either to a paper or to a maintained
page, and there are plausibly more. Each says what a report should *contain*. None of them ships a checker.

Taken together, and only as of this date: **none of the artifacts named above returns a verdict on a
submitted report.** That is a finite, dated, refutable statement about these artifacts — any one of
them can falsify it by shipping a validator — and it is not a claim about everything published in
2026.

One distinction the sentence needs, because it is the distinction the repository is built on: this is
a **standard**, not an audit. The Observatory's own work sits in the rows above — EEO-Archive audits
twelve companies' published claims — and that is audit. ERS is the instrument a report is checked
with. "None of them returns a verdict" is a claim about this artifact, not about its authors.

## 1. A leaderboard with no k and no N

`examples/leaderboard/fangcheng-2026-12.csv` holds a published top-15 (composite scores, one decimal)
and nothing else: no trial counts, no cluster counts, no model names. That is Rung C's degenerate
situation from the inside — the two inputs the rung requires are exactly the two the release does not
print.

Two caveats belong before the numbers, because this is the one case here that is **outside this
standard's scope**. It is 中国信通院's "方升" large-model composite leaderboard, released 10 December
2026: an LLM score aggregated over 132 evaluation items for 30-plus models, not a VLA success rate.
ERS-0 defines its endpoints on binomial trial outcomes, so this table would not conform even if it
printed `k` and `N`. What transfers is only the arithmetic: how many independent observations a gap of
a given size needs before it is distinguishable from noise — computed under a binomial variance
`p(1−p)`, which a composite score need not obey. The figures below are therefore an order of
magnitude, not a measurement of this table's uncertainty.

With that said, `tools/leaderboard_gap.py` computes adjacent gaps and the per-arm count under one
stated convention — two arms, 95 % interval, 80 % power,
`n = 2(z₀.₉₇₅ + z₀.₈)² p(1−p)/δ²` with `p` the mean of the two scores compared:

```
$ python3 tools/leaderboard_gap.py examples/leaderboard/fangcheng-2026-12.csv
 rank  score    gap  n_eff_needed
    1  70.95                    —
    2  65.79   5.16          1275
    3  65.09   0.70         72454
    4  63.42   1.67         12928
 ...
```

The conclusions are about the **table**, not the models: the top two are separated by a gap that
about 1 300 independent observations per arm could resolve; pairs separated by 0.02 points would need
about 93 million, two orders of magnitude beyond anything a published VLA evaluation reports. Neither
figure is a verdict — the first says the table does not rule the difference out, the second that it
cannot rule it in.

*Two corrections, recorded because both were made in public.* The figures that circulated first were
one arm, with the gap rounded to a whole percentage point: for the 5.16-point row that gives 679,
where one arm on the unrounded gap gives 638 and the two-arm convention gives 1 275. The ratio
between old and new is 2 × (5.16/5.0)² = 1.88 for that row, and it is not a constant — rounding costs
more wherever gaps are small, which is exactly where the table is most sensitive. And the script
checks the arithmetic of the table, not the fidelity of its transcription: the fifteen scores were
read off press coverage of the release, five of them (ranks 1, 10, 12, 13, 15) can be checked against
中关村在线's published table, and the other ten carry one source each. Consistency is not validity,
and this page is not exempt from its own rule.

## 2. An audit that only needs what was already published

arXiv:2611.04399 is the strongest evidence for the position this standard takes about artifacts: the
defects were found **in the published record**, without access to the benchmark's internals, and the
maintainers confirmed the three HAL findings within five weeks. Two things follow, and both are
things this standard already says in other words:

1. **The artifacts decide what can be computed.** An episode that was never graded is not a failure;
   treating it as one changes the estimand, not just the number. EEO-ERS cannot see that from inside
   a report, because a report does not ship its grader — which is why the standard separates
   *verified* from *attested* and refuses to upgrade the second to the first.
2. **Re-grading is a new measurement.** The paper says so, and it is why `rung` is about artifacts and
   not about intent: the same trajectories under a newer evaluator are a different release, and a
   report that mixes them is reporting two rungs at once.

The page's claim stays narrow: where such an audit points at a *field*, this standard has a field to
point at — `triple.clock.event` and `triple.booking` are where a report states what success is. "The
event you declared is not the event your checker implements" is a sentence about a clause, not about
a number.

## 3. A publisher that has just become a releaser

The SWE-Bench Pro audit is the first case here where the corrective work was done by the benchmark's
own maintainers with outside institutions and shipped as a new release. That changes what the release
owes a reader, and it is the change this standard exists to formalize: after revising 102 tasks and
discarding 17, the artifacts support a different rung than before, and the corrected scores are a new
measurement rather than a patch to the old one.

The boundary the audit itself keeps is worth keeping: it shows that score *levels* moved. It does not
establish that ranks moved, and nothing here treats it as having done so.

The 19.29-point and 0.05-point moves in the same correction are the useful detail. A suite mean
reports one number for a correction that moved one model by nineteen points and another by five
hundredths — the between-cell structure is doing all the work and is invisible in the aggregate. That
is ERS-1's estimand question and ERS-13's effective-size question arriving from the other direction:
not "is this difference significant" but "which quantity does this number estimate".

What a benchmark in that position owes is small and specific: a `report.json` at the rung its rebuilt
artifacts support, and a stated rung it does not claim. `examples/rung-c/report.json` is that file at
the smallest rung, and `tools/validate.py` is the check.

## 4. Five templates, one checker

The templates in §0 solve a real problem: they make a report's *contents* comparable. They do not
answer the question this repository is built around, which is whether a submitted report can be
**recomputed and rejected**. The difference is not stylistic:

| | a template | a conformance check |
| --- | --- | --- |
| input | a form, filled or not | a report with artifacts |
| output | a document | `ACCEPTED` / `REJECTED` + the blocking clause and rule ID |
| failure mode | a section left blank reads as complete | a wrong number, a wrong rung, or a claim the artifacts do not carry |
| what it costs the author | filling fields | shipping the artifacts the rung requires |

The number that makes the difference concrete is arXiv:2612.00693's: **28 and 20 runs** — what a
harness comparison on those two boards needs before it can be certified at all. A template asks the
author to describe their protocol; a conformance check asks how many runs the protocol produced,
because that is what decides whether the comparison exists. This standard's version of the same
question is the `[k, N]` interval and `n_eff`: a table that prints neither has not told a reader what
it can support.

## 5. What this page is not

It is not a rung assignment for any case above, and it is not a score. Case 1 lacks the two inputs
Rung C requires and sits outside the endpoint definition besides. Cases 2–4 are read, not recomputed:
none of those releases ships per-run data to us, so every figure attributed to them stays attributed.
A worked example that graded any of them would be doing the thing this page is about.

The neighbours in §0 are not competitors to be beaten and not authorities to be quoted for cover;
they are the standard against which this repository should be read. If a conformance layer adds
nothing to what an audit plus a template already gives a reader, it should not exist.

*Sources.* Case 1 is the published top-15 of the "方升" composite leaderboard, released by 中国信通院 on
10 December 2026 and reported by 通信世界网, 上观新闻, 央广财经, 中关村在线 and others; the CSV is the
transcription, and `tools/leaderboard_gap.py` checks its arithmetic. Cases 2–4 are read from
arXiv:2609.37771, arXiv:2611.22291, arXiv:2611.04399, arXiv:2612.00693, arXiv:2612.36344 and
arXiv:2609.08149 (with the 17 September 2026 reporting of that audit), and the templates from
arXiv:2511.21695 and arXiv:2606.09809 plus the named cards — all read on 2026-12-24.
