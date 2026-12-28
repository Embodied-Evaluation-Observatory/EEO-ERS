#!/usr/bin/env python3
"""Generate two pages about one release, from one transcription.

    readings/phail-rung-b-audit.md     -- what the ladder's rung-B formula returns on this
                                          release, why it is impossible, and whose defect it is
    readings/phail-multistep-slice.md  -- the only published count table, bounded and compared

    python3 tools/phail_audit.py --write    # regenerate both pages and the CSVs
    python3 tools/phail_audit.py --check    # fail if page, CSV and script disagree

Input is `readings/data/phail-table3-2026-12-10.json`: Table 3 of arXiv:2612.16633v1 (2026-12-10),
13 rows, transcribed from the PDF. The script re-checks the three counts the paper itself prints
before it uses the numbers -- 3,788 runs, k = 80 and n = 317 in the multi-step slice, 13 rows --
because a transcription that cannot reproduce the source's own totals is not a transcription.

The first page exists because rung B's formula returns a number no release can have: ESS > N for
thirteen of thirteen policies, while deff >= 1 implies n_eff <= N. The formula is not wrong; the
input the clause admits is. That is an attack on ERS, not on the release, and it is filed separately
(`readings/phail-rung-b-clause-defect.md`).

The second page exists because the multi-step column is the only place in the release where raw
counts are printed. It bounds each row exactly, compares three pairs read from the slice, and
prints the limitations that make the bounds optimistic.

Nothing here ranks a policy. The pages print intervals, differences, and what a reader would have to
accept to read them as more.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIT = ROOT / "readings" / "phail-rung-b-audit.md"
SLICE = ROOT / "readings" / "phail-multistep-slice.md"
DATA = ROOT / "readings" / "data" / "phail-table3-2026-12-10.json"
CSV_ESS = ROOT / "readings" / "data" / "phail-ess.csv"
CSV_MS = ROOT / "readings" / "data" / "phail-multistep.csv"
CSV_PAIRS = ROOT / "readings" / "data" / "phail-pairs.csv"

Z = 1.959963984540054


# --------------------------------------------------------------------------- distributions, stdlib

def _betacf(a: float, b: float, x: float) -> float:
    tiny, eps, itmax = 1e-300, 3e-14, 400
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, itmax + 1):
        m2 = 2 * m
        for aa in (m * (b - m) * x / ((qam + m2) * (a + m2)),
                   -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))):
            d = 1.0 + aa * d
            d = 1.0 / (d if abs(d) > tiny else tiny)
            c = 1.0 + aa / c
            c = c if abs(c) > tiny else tiny
            h *= d * c
        if abs(d * c - 1.0) < eps:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lbeta = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
    front = math.exp(a * math.log(x) + b * math.log(1.0 - x) - lbeta) / a
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _betacf(a, b, x)
    return 1.0 - math.exp(b * math.log(1.0 - x) + a * math.log(x) - lbeta) / b * _betacf(b, a, 1.0 - x)


def beta_ppf(q: float, a: float, b: float) -> float:
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if betainc(a, b, mid) < q:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def clopper_pearson(k: int, n: int, alpha: float = 0.05):
    """Exact two-sided interval for a binomial proportion."""
    lo = 0.0 if k == 0 else beta_ppf(alpha / 2, k, n - k + 1)
    hi = 1.0 if k == n else beta_ppf(1 - alpha / 2, k + 1, n - k)
    return lo, hi


def _log_choose(n: int, k: int) -> float:
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def fisher_exact(a: int, b: int, c: int, d: int) -> float:
    """Two-sided Fisher exact p for [[a, b], [c, d]], summing tables no more likely than observed."""
    n = a + b + c + d
    row1, col1 = a + b, a + c
    def logp(x: int) -> float:
        return (_log_choose(row1, x) + _log_choose(n - row1, col1 - x) - _log_choose(n, col1))
    obs = logp(a)
    total = 0.0
    for x in range(max(0, col1 - (n - row1)), min(row1, col1) + 1):
        lp = logp(x)
        if lp <= obs + 1e-9:
            total += math.exp(lp)
    return min(1.0, total)


def wilson_score(k: int, n: int) -> tuple[float, float]:
    """Wilson score interval for one binomial proportion, at the 95% level in `Z`."""
    z = Z
    p = k / n
    den = 1 + z * z / n
    center = (p + z * z / (2 * n)) / den
    half = z / den * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return center - half, center + half


def newcombe(ka: int, na: int, kb: int, nb: int) -> tuple[float, float]:
    """Newcombe hybrid (Wilson) 95% interval for the difference of two independent proportions.

    Bounds pair the opposite-sided Wilson limits, not two normal SEs; returned in points.
    """
    pA, pB = ka / na, kb / nb
    lA, uA = wilson_score(ka, na)
    lB, uB = wilson_score(kb, nb)
    lo = pA - pB - math.sqrt((pA - lA) ** 2 + (uB - pB) ** 2)
    hi = pA - pB + math.sqrt((uA - pA) ** 2 + (pB - lB) ** 2)
    return lo * 100, hi * 100


# --------------------------------------------------------------------------- data

def load() -> dict:
    return json.loads(DATA.read_text(encoding="utf-8"))


def data_sha() -> str:
    return hashlib.sha256(DATA.read_bytes()).hexdigest()


def table(doc: dict) -> list[dict]:
    keys = doc["columns"]
    return [dict(zip(keys, r)) for r in doc["rows"]]


def checks(doc: dict, rows: list[dict]) -> dict:
    fn = doc["footnote"]
    runs = sum(r["runs"] for r in rows)
    mk = sum(r["ms_k"] for r in rows)
    mn = sum(r["ms_n"] for r in rows)
    worst_ci = 0.0
    for r in rows:
        if not (r["ci_lo"] <= r["cal_pct"] <= r["ci_hi"]):
            worst_ci = max(worst_ci, abs(r["cal_pct"] - r["ci_lo"]))
    return {
        "rows": len(rows), "runs": runs, "ms_k": mk, "ms_n": mn,
        "runs_ok": runs == fn["judged_trials"], "ms_ok": (mk, mn) == (80, fn["multi_step_runs"]),
        "cal_inside_ci": worst_ci == 0.0,
    }


def ess_rows(rows: list[dict]) -> list[dict]:
    out = []
    for r in rows:
        n = r["runs"]
        p = r["cal_pct"] / 100.0
        se_ind = math.sqrt(p * (1 - p) / n)
        se_pub = (r["ci_hi"] - r["ci_lo"]) / 100.0 / (2 * Z)
        ess = n * (se_ind / se_pub) ** 2
        out.append({
            "policy": r["policy"], "n": n, "p": r["cal_pct"], "ci": (r["ci_lo"], r["ci_hi"]),
            "se_ind": se_ind * 100, "se_pub": se_pub * 100, "ess": ess, "ratio": ess / n,
            "exceeds": ess > n,
        })
    return out


def slice_rows(rows: list[dict]) -> list[dict]:
    out = []
    for r in rows:
        k, n = r["ms_k"], r["ms_n"]
        lo, hi = clopper_pearson(k, n)
        out.append({
            "policy": r["policy"], "k": k, "n": n, "raw": 100.0 * k / n,
            "lo": lo * 100, "hi": hi * 100, "width": (hi - lo) * 100,
        })
    return out


def comparisons(rows: list[dict]) -> list[dict]:
    by = {r["policy"]: r for r in rows}
    pairs = [
        ("FLUX-mimic-x", "GPT-6.2 Astra"),
        ("FLUX-mimic-x", "GPT-6 Astra"),
        ("Human teleop", "FLUX-mimic-x"),
    ]
    out = []
    for a, b in pairs:
        ra, rb = by[a], by[b]
        p = fisher_exact(ra["ms_k"], ra["ms_n"] - ra["ms_k"], rb["ms_k"], rb["ms_n"] - rb["ms_k"])
        nc_lo, nc_hi = newcombe(ra["ms_k"], ra["ms_n"], rb["ms_k"], rb["ms_n"])
        # The verdict follows the difference interval (excludes 0), matching the RoboTwin
        # readout; the Fisher p is printed alongside as a second statistic, not as the driver.
        separated = nc_lo > 0 or nc_hi < 0
        out.append({
            "a": a, "b": b, "ka": ra["ms_k"], "na": ra["ms_n"], "kb": rb["ms_k"], "nb": rb["ms_n"],
            "pa": 100.0 * ra["ms_k"] / ra["ms_n"], "pb": 100.0 * rb["ms_k"] / rb["ms_n"],
            "diff": 100.0 * (ra["ms_k"] / ra["ms_n"] - rb["ms_k"] / rb["ms_n"]),
            "nc_lo": nc_lo, "nc_hi": nc_hi,
            "p": p, "verdict": "separated" if separated else "too close to call",
        })
    return out


# --------------------------------------------------------------------------- rendering

def render_audit(doc: dict, rows: list[dict], chk: dict, ess: list[dict]) -> tuple[str, str]:
    ratios = [e["ratio"] for e in ess]
    n_exceed = sum(1 for e in ess if e["exceeds"])
    fn = doc["footnote"]
    L, A = [], None
    def A(s=""):
        L.append(s)

    A("# rung B does not hold on PhAIL — and the defect is ERS's")
    A("")
    A("This page applies `spec/rungs.md` §3 (Rung B) to one release's published numbers and prints what")
    A("comes out. It is not an assessment of the release. It is an assessment of the clause.")
    A("")
    A(f"Data: Table 3 of arXiv:{doc['source']['arxiv']} ({doc['source']['date']}), 13 rows, transcribed and")
    A(f"re-checked against the paper's own totals: Runs sum to **{chk['runs']:,}**"
      f" (paper: {fn['judged_trials']:,}), the multi-step slice sums to **k = {chk['ms_k']}, n = {chk['ms_n']}**"
      f" (paper: k = 80, n = {fn['multi_step_runs']}), rows **{chk['rows']}**. "
      f"Data file `{DATA.relative_to(ROOT)}`, sha256 `{data_sha()[:16]}...`.")
    A("")
    A("## 1. The formula, applied as written")
    A("")
    A("`spec/rungs.md` §3 gives Rung B's output as `SE_ind = sqrt(p(1-p)/n)` and")
    A("`ESS = n (SE_ind / SE_clust)^2`. Taking `SE_clust` from the release's own printed 95% interval —")
    A("half-width / 1.96 — since that is the only standard error it publishes:")
    A("")
    A("| policy | N | SE_ind (pts) | SE_pub (pts) | ESS | ESS/N |")
    A("|---|---|---|---|---|---|")
    for e in ess:
        A(f"| {e['policy']} | {e['n']:,} | {e['se_ind']:.3f} | {e['se_pub']:.3f} | {e['ess']:.0f} | "
          f"{e['ratio']:.2f} |")
    A("")
    A(f"**{n_exceed} of {len(ess)} policies return ESS > N**, at ratios {min(ratios):.2f} to {max(ratios):.2f}. "
      f"A design effect is `deff >= 1` by construction, and `n_eff = N / deff`, so `n_eff <= N` is "
      f"structural. The formula has returned a number that cannot exist. Where a cluster-correlated "
      f"protocol is the case in point — the same task solved by many policies, batched scenes — the "
      f"true design effect should push the other way, and it does on every row that this formula can "
      f"reach: it never once reports a value below N.")
    A("")
    A("## 2. Why: the interval belongs to a different estimand than the count")
    A("")
    A("PhAIL's interval is not a counting interval. The paper's headline rate is `R_p`, an empirical-Bayes")
    A("posterior mean over 266 task effects, shrunk across tasks and across policies and averaged over the")
    A("live task set; the printed interval is the posterior's spread. `N` is a count of judged episodes.")
    A("")
    A("The two are not the same object, and dividing one by the other has no referent:")
    A("")
    A("- The shrinkage borrows information across tasks and across policies, so the posterior SD is")
    A("  **legitimately** narrower than the binomial SE of `N` raw trials. Narrower is not cheating; it is")
    A("  what a model-based estimate does.")
    A("- `ESS = n (SE_ind/SE_clust)^2` asks: how many independent trials would a *design-based* mean need")
    A("  to have this SE? If the SE came from a posterior over a model quantity, the answer is not a trial")
    A("  count at all — it is the wrong question with a well-formed answer.")
    A("")
    A("This is the estimand-specificity error in `spec/ERS.md` ERS-1, in a new place: the interval belongs")
    A("to one estimand, the count to another. ERS-1 forbids exactly this at the point of *reporting*;")
    A("Rung B's input condition permits it at the point of *reading*.")
    A("")
    A("## 3. Whose defect")
    A("")
    A("ERS's. Rung B's inputs are: a per-cell rate, **a cluster-robust standard error**, `k`, and `n`. That")
    A("is a syntactic condition, and a posterior interval satisfies it. A release can therefore comply and")
    A("still hand a reader an effective size that exceeds its own trial count — `ATTACK.md` layer one,")
    A("almost verbatim: *a clause that can be satisfied while the number stays unreadable*.")
    A("")
    A("The clause needs one added condition, not a new formula: the SE must be **design-based** — the")
    A("sampling variance of the reported mean under the declared cluster structure — and not a posterior")
    A("or model-implied variance. A release whose interval is a posterior must say so, and is then at no")
    A("rung on that number, rather than at B with an impossible ESS.")
    A("")
    A("Filed as `readings/phail-rung-b-clause-defect.md`, layer 1, target `spec/rungs.md` §3 with")
    A("ERS-2. The evidence is the table above; the repro is `python3 tools/phail_audit.py`.")
    A("")
    A("## 4. Why the answer is not \"drop to C\"")
    A("")
    A("The ladder assumes, at every rung, a **design-based mean over a fixed cell set**: A and A- estimate")
    A("it from rows or counts, B from a cluster-robust SE, C brackets how much evidence exists for it")
    A("(`[k, N]`). This release's four objects are not those four:")
    A("")
    A("| object | the ladder assumes | this release declares |")
    A("|---|---|---|")
    A("| trial unit | operation or episode, per-trial rows at A | episode (Table 3 counts runs) |")
    A("| cluster | the cell's replicate, with counts per cluster | task, 266 live of 289 cataloged |")
    A(f"| estimand | design-based mean of per-cell rates | posterior mean `R_p` over task effects |")
    A(f"| design | a fixed or stratified grid | sparse partial grid, {fn['zero_run_live_tasks']} zero-run live tasks outside the expectation |")
    A("")
    A("Rung C's `[k, N]` is a bracket on the design-based cluster mean; it is not a bracket on a shrunk")
    A("posterior predictive. Reading this release at C would assert the very estimand the release")
    A("deliberately does not use — and PhAIL's method is the better instrument for its own problem")
    A("(sparse grid, session drift, skill specialisation). So the honest statement is not \"C\"; it is")
    A("**this shape is outside the ladder's scope**. That is a portability claim of the standard being")
    A("falsified, not a release being demoted.")
    A("")
    A("## 5. What would make the raw rate readable, and what the calibrated rate needs")
    A("")
    A(f"Two different asks, and only the first is a rung:")
    A("")
    A(f"- **Per-(policy, task) trials and successes** moves the *raw* rate to **A-**. The paper's own")
    A(f"  posterior is fitted over exactly this table, so publishing it is publication, not measurement.")
    A(f"- **The calibrated rate's variance provenance** — posterior parameter uncertainty, or sampling")
    A(f"  variance — decides whether it can enter any rung at all. Under the proposed condition it cannot")
    A(f"  enter B; it never could. The question that remains is what a release should print instead, and")
    A(f"  that is a spec question this page does not answer.")
    A("")
    A("## 6. Limits of this page")
    A("")
    A(f"- We read the printed interval as a symmetric 95% interval and divide by 1.96. The paper does not")
    A(f"  state the interval's construction in that detail. If it is an equal-tailed quantile interval,")
    A(f"  the SE proxy differs by a little; the sign of `ESS - N` does not.")
    A(f"- One release, thirteen rows. The structural argument (`deff >= 1`) is general; the magnitudes are")
    A(f"  not.")
    A(f"- Nothing here says PhAIL's number is wrong. The claim is narrower and harder: the standard has no")
    A(f"  way to read it, and says B.")
    A("")
    return "\n".join(L).rstrip("\n") + "\n"


def render_slice(doc: dict, rows: list[dict], sl: list[dict], cmps: list[dict]) -> tuple[str, str]:
    fn = doc["footnote"]
    widths = [s["width"] for s in sl]
    zero = [s for s in sl if s["k"] == 0][0]
    L = []
    A = L.append

    A("# PhAIL's multi-step slice: 13 exact bounds, 3 comparisons")
    A("")
    A("The multi-step column of Table 3 is the only place this release prints raw counts: `k/n` for")
    A(f"two- and three-step tasks, {fn['multi_step_runs']} runs over "
      f"{fn['multi_step_tasks'].split(' ')[0]} live tasks. Everything below is computed from those counts")
    A("and nothing else — Clopper-Pearson bounds per row, a Newcombe hybrid Wilson interval for each")
    A("pair's difference, and Fisher's exact test alongside.")
    A("")
    A("## The 13 rows")
    A("")
    A("| policy | k/n | raw % | exact 95% CI | width (pts) |")
    A("|---|---|---|---|---|")
    for s in sl:
        A(f"| {s['policy']} | {s['k']}/{s['n']} | {s['raw']:.1f} | [{s['lo']:.1f}, {s['hi']:.1f}] | {s['width']:.1f} |")
    A("")
    A(f"Widths run {min(widths):.1f} to {max(widths):.1f} points. At this slice size the bounds are the")
    A(f"number; the point estimates are decoration. `{zero['policy']}` at {zero['k']}/{zero['n']} is bounded")
    A(f"above by **{zero['hi']:.1f}%** on a two-sided 95% interval, not by 0. On ERS-13's one-sided reading")
    A(f"the same cell is bounded by `1 - 0.05^(1/8) = {100 * (1 - 0.05 ** (1 / 8)):.1f}%`. The two differ by")
    A(f"{zero['hi'] - 100 * (1 - 0.05 ** (1 / 8)):.1f} points because they answer different questions; both")
    A(f"are printed so neither is quoted as 'the' bound.")
    A("")
    A("## The three comparisons")
    A("")
    A("| A | B | k/n | Δ | Newcombe 95% CI | Fisher p | verdict |")
    A("|---|---|---|---|---|---|---|")
    for c in cmps:
        A(f"| {c['a']} | {c['b']} | {c['ka']}/{c['na']} vs {c['kb']}/{c['nb']} | {c['diff']:+.1f} pts | "
          f"[{c['nc_lo']:+.1f}, {c['nc_hi']:+.1f}] | {c['p']:.3f} | **{c['verdict']}** |")
    A("")
    A("The paper states (Sec. 5.1, third bullet; Table 3, arXiv:2612.16633v1) that on the 22 two- and")
    A("three-step tasks every autonomous model drops to a calibrated `R_p` in the 7.9–36.6% range, with")
    A("overlapping intervals on small sample counts. That range is the calibrated headline, not this")
    A("slice's raw `k/n` range: the autonomous rows here run 0.0–38.9% on the raw rates in the table.")
    A("The three pairs below are our own reading of the raw `k/n` slice — Newcombe")
    A("difference intervals and Fisher exact tests, not the paper's calibrated intervals. The verdict")
    A("follows the Newcombe interval (excludes zero); the Fisher p is printed as a second test statistic:")
    A("")
    c0, c1, c2 = cmps
    A(f"- FLUX-mimic-x against GPT-6.2 Astra: 7/18 vs 2/8, Δ {c0['diff']:+.1f} pts, Newcombe 95% CI "
      f"[{c0['nc_lo']:+.1f}, {c0['nc_hi']:+.1f}], Fisher p = {c0['p']:.3f} — too close to call; the interval spans zero.")
    A(f"- FLUX-mimic-x against GPT-6 Astra: 7/18 vs 8/23, Δ {c1['diff']:+.1f} pts, Newcombe 95% CI "
      f"[{c1['nc_lo']:+.1f}, {c1['nc_hi']:+.1f}], Fisher p = {c1['p']:.3f} — too close to call; the interval spans zero.")
    A(f"- Human teleop against FLUX-mimic-x: 19/23 vs 7/18, Δ {c2['diff']:+.1f} pts, Newcombe 95% CI "
      f"[{c2['nc_lo']:+.1f}, {c2['nc_hi']:+.1f}], Fisher p = {c2['p']:.3f} — the only pair that separates")
    A("  in this raw slice. Read the limits below before treating it as a human-over-autonomous result.")
    A("")
    A("## Limits that must be printed beside those rows")
    A("")
    A("**1. The task is the cluster, and these bounds treat trials as independent.** The slice spans")
    A(f"  {fn['multi_step_tasks'].split(' ')[0]} tasks; {fn['multi_step_runs']} runs spread over them means")
    A("  roughly fourteen runs per task. Per-task counts are not published, so the inflation cannot be")
    A("  computed — only asserted as a direction: the true intervals are wider than the ones above, and")
    A("  the two `too close to call` verdicts can only get harder to overturn.")
    A("")
    A("**2. Unpaired, over unequal task sets; the policy–task term cannot be removed.** Fisher's test is")
    A("  a 2×2 independence test on the raw counts. Each policy ran on a different subset of the 22 tasks")
    A("  (n = 18, 8, 23, 23 across the pairs), so there is no matched per-task pairing here and no table")
    A("  from which the task-difficulty and session term could be averaged out. A human-over-autonomous")
    A("  reading confounds policy with the draw of tasks and sessions. The Newcombe interval likewise")
    A("  treats the two policies' trials as independent; it does not pair by task and cannot remove the")
    A("  task-difficulty term either.")
    A("")
    A("**3. The PDF human-row aggregation rule is undeclared.** Table 3's human teleop row (19/23) does")
    A("  not state whether it keeps a per-task mean or the best run per task; the public site's human row")
    A("  now uses the best run per task (author correspondence, sent 2026-12-28 author local time;")
    A("  received 2026-12-29, UTC+8). If the PDF row is likewise")
    A("  best-of, 19/23 is selection-inflated; this slice does not assume it is a mean.")
    A("")
    A("**4. These are the raw slice rates, not the calibrated headline.** The paper's `R_p` recalibrates")
    A("  across the whole grid, and its overlapping intervals are posterior Rasch intervals; the row")
    A("  Clopper–Pearson bounds and the Newcombe intervals here are frequentist count statistics on")
    A("  the raw `k/n`. A reader comparing the two")
    A("  compares a design-based count to a model quantity, which is the error the companion page")
    A("  (`readings/phail-rung-b-audit.md`) records.")
    A("")
    A("## What it would take to sharpen this")
    A("")
    A("The paper says wider multi-step coverage would sharpen the top of the separation without giving the")
    A("number. With per-(policy, task) counts it is a budget computation: the required number of tasks")
    A("follows from the between-task spread of the difference — the computation we ran on a 50-task")
    A("suite, published separately in the EEO-Archive findings; this page quotes neither a path nor a")
    A("commit for it. Without the counts, any number quoted here would be an assumption wearing a decimal point.")
    A("")
    return "\n".join(L).rstrip("\n") + "\n"


def csv_of(header: list[str], rows: list[list]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def build():
    doc = load()
    rows = table(doc)
    chk = checks(doc, rows)
    if not (chk["runs_ok"] and chk["ms_ok"] and chk["rows"] == 13):
        raise SystemExit(f"transcription does not reproduce the paper's own totals: {chk}")
    ess = ess_rows(rows)
    sl = slice_rows(rows)
    cmps = comparisons(rows)
    audit = render_audit(doc, rows, chk, ess)
    page = render_slice(doc, rows, sl, cmps)
    ess_csv = csv_of(["policy", "n", "calibrated_pct", "ci_lo", "ci_hi", "se_ind_pts", "se_pub_pts", "ess", "ess_over_n"],
                     [[e["policy"], e["n"], e["p"], e["ci"][0], e["ci"][1],
                       f'{e["se_ind"]:.4f}', f'{e["se_pub"]:.4f}', f'{e["ess"]:.1f}', f'{e["ratio"]:.3f}'] for e in ess])
    ms_csv = csv_of(["policy", "k", "n", "raw_pct", "ci_lo", "ci_hi", "width_pts"],
                    [[s["policy"], s["k"], s["n"], f'{s["raw"]:.1f}', f'{s["lo"]:.2f}', f'{s["hi"]:.2f}',
                      f'{s["width"]:.2f}'] for s in sl])
    pairs_csv = csv_of(["policy_a", "policy_b", "ka", "na", "kb", "nb", "diff_pts",
                        "newcombe_lo", "newcombe_hi", "fisher_p", "verdict"],
                       [[c["a"], c["b"], c["ka"], c["na"], c["kb"], c["nb"], f'{c["diff"]:.1f}',
                         f'{c["nc_lo"]:.2f}', f'{c["nc_hi"]:.2f}', f'{c["p"]:.3f}', c["verdict"]]
                        for c in cmps])
    return audit, page, ess_csv, ms_csv, pairs_csv


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    audit, page, ess_csv, ms_csv, pairs_csv = build()
    files = {AUDIT: audit, SLICE: page, CSV_ESS: ess_csv, CSV_MS: ms_csv, CSV_PAIRS: pairs_csv}
    if args.write:
        for path, text in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print("wrote", path.relative_to(ROOT))
        return 0
    if args.check:
        bad = [str(p.relative_to(ROOT)) for p, t in files.items()
               if not p.exists() or p.read_text(encoding="utf-8") != t]
        if bad:
            print("out of date: " + ", ".join(bad), file=sys.stderr)
            return 1
        print("the audit pages and CSVs match the script")
        return 0
    print(audit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
