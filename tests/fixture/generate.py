#!/usr/bin/env python3
"""Build the golden fixtures for the EEO-ERS validator.

One synthetic release, generated so that every reported number is computed from
the same rows the validator will re-read: nothing here is typed twice. Four
mutations then produce the four ways a report is rejected, and the reason each
one is rejected is a clause of the standard.

The data are synthetic on purpose. They are shaped like a per-cell rate with
episodes as clusters: 16 (model, object) cells, 30 episodes per cell, 8 operations
per episode, a latent episode effect that makes the within-cell correlation
non-zero. One cell is all failures and one all successes, so ERS-8 has something
to flag.
"""
import csv
import hashlib
import io
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import validate as V  # noqa: E402  the bounds are one implementation, not two
GOLD = HERE.parent / "golden"
SEED = 20261207
MODELS = ["smolvla", "act", "openpi", "gr00t"]
OBJECTS = ["Scissors", "Bowls", "Towels", "Cups"]
EPISODES, OPS, J = 30, 8, 8


def generate_rows():
    rng = random.Random(SEED)
    rows = []
    for mi, model in enumerate(MODELS):
        for oi, obj in enumerate(OBJECTS):
            cell = f"{model}/{obj}"
            base = 0.35 + 0.12 * mi - 0.05 * oi
            const = None
            if cell == "smolvla/Towels":
                base, const = 0.0, 0            # constant-failure cell, must be flagged
            if cell == "act/Bowls":
                base, const = 1.0, 1            # constant-success cell, must be flagged
            cell_shift = rng.gauss(0, 0.25)     # between-episode heterogeneity
            for e in range(EPISODES):
                ep_p = min(1.0, max(0.0, base + cell_shift + rng.gauss(0, 0.30)))
                cluster = f"{cell}#{e:02d}"
                for o in range(OPS):
                    p = const if const is not None else min(1.0, max(0.0, ep_p + rng.gauss(0, 0.12)))
                    ok = p if const is not None else (1 if rng.random() < p else 0)
                    rows.append({
                        "cell": cell, "cluster_id": cluster, "trial_id": f"{cluster}-{o}",
                        "outcome": ok,
                        "t_success": round(28 + 22 * rng.random(), 2) if ok else "",
                        "t_end": round(30 + 30 * rng.random(), 2),
                    })
    return rows


def stats(counts):
    k = len(counts)
    N = sum(n for n, _ in counts)
    p_bar = sum(s for _, s in counts) / N
    msw = sum(n * (s / n) * (1 - s / n) for n, s in counts) / (N - k)
    msb = sum(n * (s / n - p_bar) ** 2 for n, s in counts) / (k - 1)
    n0 = (N - sum(n * n for n, _ in counts) / N) / (k - 1)
    den = msb + (n0 - 1) * msw
    rho = None if den == 0 else (msb - msw) / den
    return {"k": k, "N": N, "msw": msw, "msb": msb, "n0": n0, "rho": rho}


def main():
    rows = generate_rows()
    by_cell = {}
    for r in rows:
        by_cell.setdefault(r["cell"], {}).setdefault(r["cluster_id"], [0, 0])
        by_cell[r["cell"]][r["cluster_id"]][0] += 1
        by_cell[r["cell"]][r["cluster_id"]][1] += int(r["outcome"])

    num = den = 0.0
    cell_rows = []
    flagged = []
    for cell, eps in by_cell.items():
        counts = [(v[0], v[1]) for v in eps.values()]
        st = stats(counts)
        s_tot = sum(c[1] for c in counts)
        n_tot = sum(c[0] for c in counts)
        rate = s_tot / n_tot
        flag = "constant-failure" if s_tot == 0 else ("constant-success" if s_tot == n_tot else None)
        if flag:
            flagged.append(cell)
        if st["rho"] is not None:
            num += st["msb"] - st["msw"]
            den += st["msb"] + (st["n0"] - 1) * st["msw"]
        m = None if st["rho"] is None else round(n_tot / (1 + (J - 1) * st["rho"]), 1)
        row = {"cell": cell, "n": n_tot, "successes": s_tot, "rate": round(rate, 4),
               "rho": None if st["rho"] is None else round(st["rho"], 4),
               "deff": None if st["rho"] is None else round(1 + (J - 1) * st["rho"], 3),
               "n_eff": None if st["rho"] is None else round(n_tot / (1 + (J - 1) * st["rho"]), 1),
               "flag": flag}
        # Clopper-Pearson assumes independent trials, so every bound here is computed at the
        # cell's effective size, not at its operation count: 240 operations inside 30 episodes
        # are not 240 independent trials.
        m = m if m is not None else float(len(eps))
        # a count of zero is a bound, not a zero: both ends print their exact one-sided limit
        if s_tot == 0:
            row["upper95"] = round(V.exact_upper_zero(m), 4)
        elif s_tot == n_tot:
            row["lower95"] = round(V.exact_lower_full(m), 4)
        # the scaled count is rounded down (see ERS-13): a lower bound may not be raised by the
        # conversion from operations to effective trials
        x = math.floor(s_tot * m / n_tot + 1e-9)
        if V.exact_lower(float(x), m) >= 0.95:
            row["at_floor"] = True
        if m < 59 and not row.get("at_floor"):
            row["attainable_max"] = round(V.exact_lower_full(m), 4)
        cell_rows.append(row)
        cell_rows[-1]["J"] = J

    pooled = num / den
    N = len(rows)
    deff = 1 + (J - 1) * pooled
    n_eff = N / deff

    # cluster bootstrap, resampling episodes within each cell
    rng = random.Random(SEED + 1)
    boots = []
    for _ in range(2000):
        bnum = bden = 0.0
        for cell, eps in by_cell.items():
            keys = list(eps)
            pick = [keys[rng.randrange(len(keys))] for _ in keys]
            counts = [(eps[x][0], eps[x][1]) for x in pick]
            st = stats(counts)
            if st["rho"] is None:
                continue
            bnum += st["msb"] - st["msw"]
            bden += st["msb"] + (st["n0"] - 1) * st["msw"]
        if bden:
            boots.append(bnum / bden)
    boots.sort()
    lo, hi = boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots))]

    # CSVs first: the report carries their digests, so the digests must exist
    # before the report can be written. Nothing here is typed twice.
    acc = GOLD / "accepted"
    acc.mkdir(parents=True, exist_ok=True)
    with (acc / "trials.csv").open("w", newline="") as fh:
        w = csv.DictWriter(
            fh,
            fieldnames=["cell", "cluster_id", "trial_id", "outcome", "t_success", "t_end"],
            lineterminator="\n",
        )
        w.writeheader()
        w.writerows(rows)
    cluster_rows = [{"cluster": key, "cell": cell, "n": eps[key][0], "successes": eps[key][1]}
                    for cell, eps in by_cell.items() for key in sorted(eps)]
    with (acc / "counts.csv").open("w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["cluster", "cell", "n", "successes"])
        for c in cluster_rows:
            w.writerow([c["cluster"], c["cell"], c["n"], c["successes"]])

    def digest(name):
        import hashlib
        return hashlib.sha256((acc / name).read_bytes()).hexdigest()

    report = {
        "ers_version": "0.10.2-draft",
        "standard_version_cited": "EEO-ERS 0.10.2-draft",
        "conformance_target": "benchmark_report",
        "report": {
            "benchmark": "ERS-fixture (synthetic)",
            "url": "https://example.org/ers-fixture",
            "release": {"id": "2026-12-07", "date": "2026-12-07", "commit": "0" * 40},
        },
        "triple": {
            "trial_unit": "operation", "cluster_unit": "episode", "cell": "model×object",
            "estimand": "within-cell success rate",
            "estimand_form": "participant-average",
            "attribution": "composite",
            "single_cluster_per_cell": False,
            "clock": {"tau_s": 30, "event": "operation completed within 30 s"},
            "booking": {"failure": "counted as failure at the clock",
                        "censoring": "none; unstarted operations booked as failures"},
        },
        "rung": {"claimed": "A", "estimator": "one-way ICC(1) on episode clusters, binary outcome"},
        "units": {"N": N, "J": J, "k": sum(len(v) for v in by_cell.values()),
                  "m": len(by_cell), "declared_cells": len(by_cell)},
        "correlation": {"rho": round(pooled, 4), "rho_ci95": [round(lo, 4), round(hi, 4)],
                        "deff": round(deff, 3), "n_eff": round(n_eff, 1),
                        "se_basis": "cluster", "pooling_rule": "variance ratio"},
        "cells": cell_rows,
        "clusters": cluster_rows,
        "degenerate": {"rule": "cells with 0 % or 100 % success are flagged and retained, never dropped",
                       "flagged": flagged, "excluded": False},
        "artifacts": {
            "version": "ers-artifacts/0.9",
            "per_trial": {"path": "trials.csv", "schema": "ers-trials/0.9",
                          "fields": ["cell", "cluster_id", "trial_id", "outcome", "t_success", "t_end"],
                          "sha256": digest("trials.csv")},
            "counts": {"path": "counts.csv", "schema": "ers-counts/0.9",
                       "sha256": digest("counts.csv")},
            "headline_recompute": {"commit": "0" * 40, "seeds": [SEED],
                                   "scripts": [{"path": "tests/fixture/generate.py",
                                                "sha256": hashlib.sha256(
                                                    (Path(__file__).resolve()).read_bytes()).hexdigest()}],
                                   "tolerance_abs": 0.002},
        },
        "preregistration": {
            "metric": "per-cell operation success rate at τ = 30 s",
            "threshold": "operation complete within 30 s",
            "analysis_plan": "one-way ICC(1) on episode clusters; task bootstrap B=2000",
            "exclusions": "none declared before the run",
            "cohort_rule": "all 16 cells in the release are in the headline cohort",
        },
        "claims_tests": ["binary τ=30"],
        "type1": [{"test": "binary τ=30", "alpha": 0.05, "rate": 0.049, "replications": 1600, "B": 999,
                   "resolution_min": round(1 / 1000, 5), "attainable_max": 0.049,
                   "attainable_max_comparison": "<", "replications": 1600,
                   "replications_basis": "per-policy", "rate_rounding_decimals": 3, "successes": 78,
                   "split": "same-model"}],
        "annotation": {"manual_review_fraction": 0.41, "disagreement_rate": 0.06,
                       "subpopulation_headlines": [{"sub": "reviewed", "rho": 0.201},
                                                   {"sub": "classifier", "rho": 0.194}],
                       "size_predicts_outcome": False, "equal_weighted": 0.196},
        "budget": None,
        "attestations": [
            {"clause": "ERS-3", "by": "Fixture Maintainer", "role": "benchmark maintainer",
             "date": "2026-11-01", "evidence": "https://example.org/prereg/2026-11-01",
             "evidence_sha256": "0" * 64,
             "statement": "metric, threshold and cohort rules fixed before the first scored run"},
            {"clause": "ERS-5", "by": "Fixture Maintainer", "role": "benchmark maintainer",
             "date": "2026-12-06", "evidence": "https://example.org/repro/2026-12-06",
             "evidence_sha256": "1" * 64,
             "statement": "headline reproduced from the pinned commit to 0.002 absolute"},
            {"clause": "ERS-6", "by": "Fixture Maintainer", "role": "benchmark maintainer",
             "date": "2026-12-05", "evidence": "https://example.org/type1/2026-12-05",
             "evidence_sha256": "2" * 64,
             "statement": "Type-I table from the same-model split, B = 999"},
            {"clause": "ERS-7", "by": "Fixture Maintainer", "role": "benchmark maintainer",
             "date": "2026-12-05", "evidence": "https://example.org/annotation/2026-12-05",
             "evidence_sha256": "3" * 64,
             "statement": "41 % manual review; disagreement 6 %; subpopulations reported"},
        ],
    }

    (acc / "report.json").write_text(json.dumps(report, indent=2) + "\n")

    # ---- rejected variants: each fails for exactly one clause ------------------
    import copy

    def variant(name, mutate):
        d = copy.deepcopy(report)
        mutate(d)
        p = GOLD / name
        p.mkdir(parents=True, exist_ok=True)
        cal = d.pop("_cal", None)
        (p / "report.json").write_text(json.dumps(d, indent=2) + "\n")
        for f in ("trials.csv", "counts.csv"):
            import shutil
            shutil.copyfile(acc / f, p / f)   # bytes, so the digests stay valid

    def budget_on_floor(d):
        """Rung C, no point estimates, and a sample-size recommendation built on k."""
        d["rung"]["claimed"] = "C"
        d["correlation"] = {"se_basis": "cluster", "floor_interval": [d["units"]["k"], d["units"]["N"]]}
        d["budget"] = {"claimed_episodes": 30, "basis": "floor_k",
                       "uses": "floor"}
        for c in d["cells"]:
            for f in ("rho", "deff", "n_eff"):
                c.pop(f, None)

    def unit_confusion(d):
        """n_eff reported as J/deff: the column is in cluster units, not trial units."""
        d["rung"]["claimed"] = "A-"
        d["correlation"]["n_eff"] = round(J / d["correlation"]["deff"], 1)

    def missing_triple(d):
        d["triple"].pop("estimand")
        d["triple"].pop("estimand_form")

    def unflagged_degenerate(d):
        for c in d["cells"]:
            if c["cell"] == "smolvla/Towels":
                c["flag"] = None
        d["degenerate"]["flagged"] = [f for f in d["degenerate"]["flagged"] if f != "smolvla/Towels"]

    def cell_is_cluster(d):
        """One cluster per cell, reported as a per-cell rate: the 2.9 error's shape.

        The cluster table is collapsed so each (policy, task) cell holds exactly one cluster,
        while cell and cluster_unit are *different strings* ("model/object" and "task") — the
        case a string-equality gate misses.
        """
        d["triple"].update({"cell": "model/object", "cluster_unit": "task",
                            "estimand": "per-cell success rate",
                            "estimand_form": "per-cell rate"})
        agg = {}
        for c in d["clusters"]:
            key = c["cell"]
            a = agg.setdefault(key, {"cluster": key + "/main", "cell": key, "n": 0, "successes": 0})
            a["n"] += c["n"]
            a["successes"] += c["successes"]
        d["clusters"] = list(agg.values())
        d["units"]["k"] = len(agg)
        d["units"]["J"] = 240
        d["rung"]["claimed"] = "C"
        d["correlation"] = {"se_basis": "cluster", "floor_interval": [len(agg), d["units"]["N"]]}
        for f in ("rho", "deff", "n_eff", "rho_ci95", "pooling_rule"):
            d["correlation"].pop(f, None)
        for c in d["cells"]:
            for f in ("rho", "deff", "n_eff", "J"):
                c.pop(f, None)

    variant("rejected_cell_is_cluster", cell_is_cluster)

    def mixed_singleton_cell(d):
        """A mixed suite: most cells hold many clusters, a few hold exactly one.

        The per-cell rho of those few is not identifiable, and "all cells hold one cluster"
        never fires on this shape — which is why the gate has to be per cell.
        """
        d["triple"].update({"estimand": "per-cell success rate", "estimand_form": "per-cell rate",
                            "single_cluster_per_cell": False})
        keep = {}
        for c in d["clusters"]:
            keep.setdefault(c["cell"], []).append(c)
        first = sorted(keep)[:3]
        for name in first:
            rows = keep[name]
            keep[name] = [dict(rows[0], cluster=name + "/main", n=sum(r["n"] for r in rows),
                               successes=sum(r["successes"] for r in rows))]
        d["clusters"] = [c for name in sorted(keep) for c in keep[name]]
        d["units"]["k"] = len(d["clusters"])
        # floor form: no point estimates, so the only thing under test is the structural gate
        d["rung"]["claimed"] = "C"
        d["correlation"] = {"se_basis": "cluster",
                            "floor_interval": [d["units"]["k"], d["units"]["N"]]}
        for f in ("rho", "deff", "n_eff", "rho_ci95", "pooling_rule"):
            d["correlation"].pop(f, None)
        for c in d["cells"]:
            for f in ("rho", "deff", "n_eff", "J"):
                c.pop(f, None)

    variant("rejected_mixed_singleton_cell", mixed_singleton_cell)

    def rate_tie(d):
        """The count and the rate meet at a rounding tie: 17/400 = 0.0425 prints 0.043."""
        t = d["type1"][0]
        t.update({"replications": 400, "replications_basis": "per-cell",
                  "successes": 17, "rate": 0.042})

    variant("rejected_rate_tie", rate_tie)

    variant("rejected_budget_on_floor", budget_on_floor)
    variant("rejected_unit_confusion", unit_confusion)
    variant("rejected_missing_triple", missing_triple)
    variant("rejected_degenerate_unflagged", unflagged_degenerate)

    # ---- accepted floor case: k = 1, cells are the clusters, no correlation ----
    # This is the RoboDojo-per-task shape: one cluster per cell, so the between-cell
    # share is task heterogeneity and there is no per-cell design effect to report.
    def floor_k1():
        d = copy.deepcopy(report)
        d["rung"]["claimed"] = "C"
        d["triple"].update({"cell": "task", "cluster_unit": "task", "estimand": "suite mean",
                            "estimand_form": "cluster-average", "single_cluster_per_cell": True})
        d["units"] = {"N": N, "k": 1, "declared_cells": 1}
        d["correlation"] = {"se_basis": "cluster", "floor_interval": [1, N]}
        d["cells"] = []
        d["clusters"] = []
        d["degenerate"] = {"rule": "constant-outcome cells are declared, not dropped", "excluded": False}
        d["artifacts"].pop("per_trial")
        d["artifacts"].pop("counts")
        return d

    p = GOLD / "accepted_floor_k1"
    p.mkdir(parents=True, exist_ok=True)
    (p / "report.json").write_text(json.dumps(floor_k1(), indent=2) + "\n")

    # ---- world-model extension: a judge, a planner, and seeds ------------------
    # The three clauses added in 0.10 are conditional: a report that judges with a model owes
    # a calibration table, a report that plans with a learned model owes its search budget, and
    # a report that averages seeds owes the per-seed values. This fixture is the accepted shape
    # of all three at once, with every number computed from the counts printed beside it.
    def calibration_bytes(tp=180, fp=12, tn=150, fn=8):
        """One row per labelled case, two 0/1 columns. The 2x2 the report prints must equal this."""
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(["case", "human", "judge"])
        i = 0
        for human, judge, count in ((1, 1, tp), (0, 1, fp), (0, 0, tn), (1, 0, fn)):
            for _ in range(count):
                w.writerow([f"c{i:04d}", human, judge])
                i += 1
        return buf.getvalue().encode()

    CAL = calibration_bytes()
    import hashlib as _h
    CAL_SHA = _h.sha256(CAL).hexdigest()

    def wm_blocks(d, cal_sha=CAL_SHA):
        tp, fp, tn, fn = 180, 12, 150, 8
        n = tp + fp + tn + fn
        po = (tp + tn) / n
        pe = ((tp + fn) / n) * ((tp + fp) / n) + ((fp + tn) / n) * ((fn + tn) / n)
        kap = (po - pe) / (1 - pe)
        d["judges"] = [{
            "scope": "operation success at tau = 30 s, video-scored",
            "implementation": "video-scorer@2026.11, sha256 " + "9" * 64,
            "reference": "human",
            "reference_artifact": {"path": "calibration.csv", "sha256": cal_sha},
            "n": n,
            "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
            "kappa": round(kap, 4),
            "kappa_ci95": [round(kap - 0.034, 4), round(kap + 0.034, 4)],
            "kappa_ci95_width": 0.068,
            "raw_agreement": round(po, 4),
            "false_pass_rate": round(fp / (fp + tn), 4),
            "false_fail_rate": round(fn / (fn + tp), 4),
            "human_human_kappa": 0.91,
            "recalibrated_for": ["video-scorer@2026.11"],
        }]
        cand, iters = 384, 1
        d["planner"] = {
            "interface": "guarded",
            "search": {"candidates": cand, "iterations": iters,
                       "queries_per_decision": cand * iters,
                       "adaptive": False, "queries_actual": cand * iters,
                       "horizon_steps": 5,
                       "replan": "per decision; open-loop inside a plan"},
            "latency_ms": 4.8,
            "hardware": "single L40S",
            "modes": [{"interface": "direct", "success_rate": 0.9561},
                      {"interface": "guarded", "success_rate": 0.9658}],
            "headline_mode": "direct",
            "budget_ratio": {"baseline_queries": 9000, "ratio": round(9000 / (cand * iters), 2),
                             "basis": "budget"},
        }
        per = [0.9412, 0.9603, 0.9651, 0.9578]
        d["stability"] = {
            "seeds": len(per), "per_seed": per,
            "headline": round(sum(per) / len(per), 4),
            "aggregation": "mean",
            "diagnostic": {"name": "collapse: sample-variation energy fraction",
                           "threshold": 0.05,
                           "per_seed": ["normal", "normal", "normal", "degraded"]},
            "training": {"runs_started": 6, "runs_reported": len(per),
                         "exclusions": [{"count": 2, "reason": "diverged before epoch 1"}],
                         "selection_rule": "all"},
        }
        return d

    def write_case(name, d):
        p = GOLD / name
        p.mkdir(parents=True, exist_ok=True)
        cal = d.pop("_cal", None)
        (p / "report.json").write_text(json.dumps(d, indent=2) + "\n")
        for f in ("trials.csv", "counts.csv"):
            import shutil
            shutil.copyfile(acc / f, p / f)
        if d.get("judges"):
            (p / "calibration.csv").write_bytes(CAL if cal is None else cal)

    wm = wm_blocks(copy.deepcopy(report))
    write_case("accepted_wm", wm)

    # Two ACCEPTED planner shapes, because over-tightening is a regression too and until 0.10.1
    # the suite had no passing adaptive planner and no passing direct one — only the fixed
    # guarded planner in `accepted_wm`.
    wm_adaptive = copy.deepcopy(wm)
    wm_adaptive["planner"]["search"].update({"adaptive": True, "queries_actual": 300})
    write_case("accepted_planner_adaptive", wm_adaptive)

    # `direct` scores no candidates: no horizon, no replan rule, no measured usage, and no ratio
    # to print. If the conditional in the schema or in check_ers12 is removed, this case rejects.
    wm_direct = copy.deepcopy(wm)
    direct_search = wm_direct["planner"]["search"]
    direct_search.update({"candidates": 0, "iterations": 1, "queries_per_decision": 0})
    for k in ("queries_actual", "horizon_steps", "replan", "adaptive"):
        direct_search.pop(k, None)
    wm_direct["planner"]["interface"] = "direct"
    wm_direct["planner"]["modes"] = [{"interface": "direct", "success_rate": 0.9561}]
    wm_direct["planner"]["headline_mode"] = "direct"
    wm_direct["planner"].pop("budget_ratio", None)
    write_case("accepted_planner_direct", wm_direct)

    def judge_no_reference(d):
        d["judges"][0]["reference"] = "none"
        d["judges"][0]["human_human_kappa"] = 0.91

    def planner_budget(d):
        d["planner"]["search"].update({"candidates": 300, "iterations": 30})

    def seed_dispersion(d):
        d["stability"]["per_seed"] = [0.9412, 0.9603, 0.9651, 0.9100]

    def refit(d, tp, fp, tn, fn, cal):
        """Rebuild the judge from its own labels, so the only thing wrong is the empty margin."""
        n = tp + fp + tn + fn
        po = (tp + tn) / n
        pe = ((tp + fn) / n) * ((tp + fp) / n) + ((fp + tn) / n) * ((fn + tn) / n)
        kap = (po - pe) / (1 - pe)
        j = d["judges"][0]
        j["n"] = n
        j["confusion"] = {"tp": tp, "fp": fp, "tn": tn, "fn": fn}
        j["kappa"] = round(kap, 4)
        j["kappa_ci95"] = [round(kap - 0.034, 4), round(kap + 0.034, 4)]
        j["kappa_ci95_width"] = 0.068
        j["raw_agreement"] = round(po, 4)
        j["false_pass_rate"] = round(fp / (fp + tn), 4) if (fp + tn) else 0.0
        j["false_fail_rate"] = round(fn / (fn + tp), 4)
        j["reference_artifact"]["sha256"] = hashlib.sha256(cal).hexdigest()
        d["_cal"] = cal

    def judge_empty_cell(d):
        # a table with an empty margin: the interval is not estimable and kappa is undefined at
        # one end, so the calibration bends nothing anyone can compute. Everything else in the
        # table is rebuilt from the same labels, so this one defect is the only one on show.
        refit(d, 180, 0, 150, 8, calibration_bytes(180, 0, 150, 8))

    def judge_artifact_mismatch(d):
        d["judges"][0]["reference_artifact"]["sha256"] = "0" * 64

    def planner_actual(d):
        d["planner"]["search"].update({"adaptive": True, "queries_actual": 5000})

    # 0.10.1 erratum (issue #1): the three items ERS-12 declares but nothing checked. Each case
    # is a single deletion from `accepted_wm`, so a pass here means the requirement is unreachable
    # again. They are separate cases rather than one because a validator that rejects on the wrong
    # rule teaches the reader the wrong clause — see run_fixture.sh's note on this.
    def planner_horizon(d):
        del d["planner"]["search"]["horizon_steps"]

    def planner_replan(d):
        del d["planner"]["search"]["replan"]

    def planner_fixed_noactual(d):
        d["planner"]["search"].pop("queries_actual", None)

    def planner_masked(d):
        # replan missing and the budget failing to multiply at once: the point is that the two
        # rules are dispatched independently, which is what 0.10.1 touched in check_ers12.
        del d["planner"]["search"]["replan"]
        d["planner"]["search"].update({"candidates": 300, "iterations": 30})

    def script_missing(d):
        d["artifacts"]["headline_recompute"]["scripts"] = ["tools/not-a-script.py"]

    def component_no_ablation(d):
        d["triple"]["attribution"] = "component:planner"

    def training_ledger(d):
        d["stability"]["training"]["exclusions"] = [{"count": 1, "reason": "diverged"}]

    def comparison_overlap(d):
        d["stability"]["comparisons"] = [{"a": d["cells"][0]["cell"], "b": d["cells"][1]["cell"],
                                          "method": "interval_overlap"}]

    def floor_unreachable_silent(d):
        """A 30-cluster constant cell cannot reach the floor; drop the label that says so."""
        for c in d["cells"]:
            if c.get("attainable_max") is not None:
                c.pop("attainable_max")
                c.pop("floor_unreachable", None)

    def bound_at_operations(d):
        """Print the zero-count bound at the 240 operations instead of the 100 effective trials."""
        for c in d["cells"]:
            if c["successes"] == 0:
                c["upper95"] = round(1 - 0.05 ** (1.0 / c["n"]), 4)

    def neff_rewritten(d):
        """Rewrite the effective size without touching the design effect that produced it.

        The point is that two clauses read the same column: ERS-2 checks the report's n_eff against
        N/deff (R-2.10), ERS-13 checks the cell's (R-13.22). A report that rewrites one of them
        must fail both, or one check is masking the other.
        """
        d["correlation"]["n_eff"] = round(d["correlation"]["n_eff"] * 2, 1)
        for c in d["cells"]:
            if c.get("n_eff") is not None:
                c["n_eff"] = round(c["n_eff"] * 2, 1)
                break

    def zero_bound_missing(d):
        for c in d["cells"]:
            c.pop("upper95", None)

    for name, mutate in (("rejected_judge_no_reference", judge_no_reference),
                         ("rejected_judge_empty_cell", judge_empty_cell),
                         ("rejected_judge_artifact_mismatch", judge_artifact_mismatch),
                         ("rejected_planner_budget", planner_budget),
                         ("rejected_planner_actual", planner_actual),
                         ("rejected_planner_horizon", planner_horizon),
                         ("rejected_planner_replan", planner_replan),
                         ("rejected_planner_fixed_noactual", planner_fixed_noactual),
                         ("rejected_planner_masked", planner_masked),
                         ("rejected_seed_dispersion", seed_dispersion),
                         ("rejected_script_missing", script_missing),
                         ("rejected_component_no_ablation", component_no_ablation),
                         ("rejected_training_ledger", training_ledger),
                         ("rejected_comparison_overlap", comparison_overlap),
                         ("rejected_zero_bound_missing", zero_bound_missing),
                         ("rejected_floor_unreachable_silent", floor_unreachable_silent),
                         ("rejected_bound_at_operations", bound_at_operations),
                         ("rejected_neff_rewritten", neff_rewritten)):
        d = copy.deepcopy(wm)
        mutate(d)
        write_case(name, d)

    # ACCEPTED cases also assert their warning set: "no blocking clause" must not be the only
    # thing a pass means, or a compliant-but-warned release reads the same as a clean one.
    # Every case asserts its verdict, the clauses that blocked it, AND the rule IDs that fired:
    # 0.10.1's whole point was that a missing horizon must be attributed to ERS-12 rather than to a
    # bare schema violation, so a case that rejects for the right clause on the wrong rule is a
    # regression the clause-level assertion cannot see. `rules` is computed in run_fixture.sh from
    # the validator's findings, so R-SCHEMA appears wherever a required field was deleted.
    expected = {
        "accepted": {"verdict": "ACCEPTED", "blocking": [], "warnings": [], "rules": []},
        "accepted_floor_k1": {"verdict": "ACCEPTED", "blocking": [], "warnings": [], "rules": []},
        "accepted_wm": {"verdict": "ACCEPTED", "blocking": [], "warnings": [], "rules": []},
        # over-tightening is a regression too: an adaptive planner under its budget, and a direct
        # planner that has no horizon, no replan rule and no measured usage, both pass
        "accepted_planner_adaptive": {"verdict": "ACCEPTED", "blocking": [], "warnings": [],
                                      "rules": []},
        "accepted_planner_direct": {"verdict": "ACCEPTED", "blocking": [], "warnings": [],
                                    "rules": []},
        "rejected_budget_on_floor": {"verdict": "REJECTED", "blocking": ["ERS-9"],
                                     "rules": ["R-9.3"]},
        "rejected_unit_confusion": {"verdict": "REJECTED", "blocking": ["ERS-2"],
                                    "rules": ["R-2.10"]},
        "rejected_missing_triple": {"verdict": "REJECTED", "blocking": ["ERS-1"],
                                    "rules": ["R-1.1", "R-SCHEMA"]},
        "rejected_degenerate_unflagged": {"verdict": "REJECTED", "blocking": ["ERS-8"],
                                          "rules": ["R-8.3"]},
        "rejected_cell_is_cluster": {"verdict": "REJECTED", "blocking": ["ERS-1"],
                                     "rules": ["R-1.4"]},
        "rejected_mixed_singleton_cell": {"verdict": "REJECTED", "blocking": ["ERS-1"],
                                          "rules": ["R-1.4"]},
        "rejected_rate_tie": {"verdict": "REJECTED", "blocking": ["ERS-6"], "rules": ["R-6.4h"]},
        "rejected_judge_no_reference": {"verdict": "REJECTED", "blocking": ["ERS-11"],
                                        "rules": ["R-11.2"]},
        "rejected_planner_budget": {"verdict": "REJECTED", "blocking": ["ERS-12"],
                                    "rules": ["R-12.2"]},
        # the empty margin lifts kappa above the human ceiling as a side effect, so this case
        # carries one warning as well as one blocking clause — both are asserted
        "rejected_judge_empty_cell": {"verdict": "REJECTED", "blocking": ["ERS-11"],
                                      "warnings": ["ERS-11"], "rules": ["R-11.3c"]},
        "rejected_judge_artifact_mismatch": {"verdict": "REJECTED", "blocking": ["ERS-11"],
                                             "rules": ["R-11.1c"]},
        "rejected_planner_actual": {"verdict": "REJECTED", "blocking": ["ERS-12"],
                                    "rules": ["R-12.5c"]},
        "rejected_planner_horizon": {"verdict": "REJECTED", "blocking": ["ERS-12"],
                                     "rules": ["R-12.1b", "R-SCHEMA"]},
        "rejected_planner_replan": {"verdict": "REJECTED", "blocking": ["ERS-12"],
                                    "rules": ["R-12.1c", "R-SCHEMA"]},
        "rejected_planner_fixed_noactual": {"verdict": "REJECTED", "blocking": ["ERS-12"],
                                            "rules": ["R-12.5a", "R-SCHEMA"]},
        # both faults in one report: the two rules must fire independently, because 0.10.1 changed
        # how check_ers12 dispatches them and a masked failure would hide the second one
        "rejected_planner_masked": {"verdict": "REJECTED", "blocking": ["ERS-12"],
                                    "rules": ["R-12.1c", "R-12.2", "R-SCHEMA"]},
        "rejected_seed_dispersion": {"verdict": "REJECTED", "blocking": ["ERS-13"],
                                     "rules": ["R-13.3"]},
        "rejected_script_missing": {"verdict": "REJECTED", "blocking": ["ERS-5"],
                                    "rules": ["R-5.4"]},
        "rejected_component_no_ablation": {"verdict": "REJECTED", "blocking": ["ERS-1"],
                                           "rules": ["R-1.4"]},
        "rejected_training_ledger": {"verdict": "REJECTED", "blocking": ["ERS-13"],
                                     "rules": ["R-13.14"]},
        "rejected_comparison_overlap": {"verdict": "REJECTED", "blocking": ["ERS-13"],
                                        "rules": ["R-13.18", "R-SCHEMA"]},
        "rejected_zero_bound_missing": {"verdict": "REJECTED", "blocking": ["ERS-13"],
                                        "rules": ["R-13.9"]},
        # the two sentinels 0.10.2 needed, both of them cases the old rule accepted:
        # a 240/240 cell is 30 independent episodes, so 0.9050 is its ceiling and not 0.9876,
        # and a zero-count bound printed at 240 operations claims 0.0124 where 30 episodes
        # license 0.0950.
        "rejected_floor_unreachable_silent": {"verdict": "REJECTED", "blocking": ["ERS-13"],
                                              "rules": ["R-13.19"]},
        "rejected_bound_at_operations": {"verdict": "REJECTED", "blocking": ["ERS-13"],
                                         "rules": ["R-13.20"]},
        # two clauses read the same column, and a rewrite of it has to trip both: if one check
        # cover for the other, a report can move its own effective size and be told once
        "rejected_neff_rewritten": {"verdict": "REJECTED", "blocking": ["ERS-13", "ERS-2"],
                                    "rules": ["R-2.10", "R-13.22"]},
    }
    (GOLD / "expected.json").write_text(json.dumps(expected, indent=2) + "\n")
    print(f"wrote golden fixtures: N={N} clusters={report['units']['k']} "
          f"rho={pooled:.4f} [{lo:.3f}, {hi:.3f}] deff={deff:.3f} n_eff={n_eff:.1f} "
          f"flagged={flagged}")


if __name__ == "__main__":
    main()
