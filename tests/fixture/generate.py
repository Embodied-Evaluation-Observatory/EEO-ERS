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
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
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
        cell_rows.append({"cell": cell, "n": n_tot, "successes": s_tot, "rate": round(rate, 4),
                          "rho": None if st["rho"] is None else round(st["rho"], 4),
                          "deff": None if st["rho"] is None else round(1 + (J - 1) * st["rho"], 3),
                          "n_eff": None if st["rho"] is None else round(n_tot / (1 + (J - 1) * st["rho"]), 1),
                          "flag": flag})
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

    report = {
        "ers_version": "0.9.0-draft",
        "standard_version_cited": "EEO-ERS 0.9.0-draft",
        "report": {
            "benchmark": "ERS-fixture (synthetic)",
            "url": "https://example.org/ers-fixture",
            "release": {"id": "2026-12-07", "date": "2026-12-07", "commit": "0" * 40},
        },
        "triple": {
            "trial_unit": "operation", "cluster_unit": "episode", "cell": "model×object",
            "estimand": "within-cell success rate",
            "estimand_form": "participant-average",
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
        "clusters": [{"cluster": key, "cell": cell, "n": eps[key][0], "successes": eps[key][1]}
                     for cell, eps in by_cell.items() for key in sorted(eps)],
        "degenerate": {"rule": "cells with 0 % or 100 % success are flagged and retained, never dropped",
                       "flagged": flagged},
        "artifacts": {
            "version": "ers-artifacts/0.9",
            "per_trial": {"path": "trials.csv", "schema": "ers-trials/0.9",
                          "fields": ["cell", "cluster_id", "trial_id", "outcome", "t_success", "t_end"]},
            "counts": {"path": "counts.csv", "schema": "ers-counts/0.9"},
            "headline_recompute": {"commit": "0" * 40, "seeds": [SEED],
                                   "scripts": ["tests/fixture/generate.py"], "tolerance_abs": 0.002},
        },
        "preregistration": {
            "metric": "per-cell operation success rate at τ = 30 s",
            "threshold": "operation complete within 30 s",
            "analysis_plan": "one-way ICC(1) on episode clusters; task bootstrap B=2000",
            "exclusions": "none declared before the run",
            "cohort_rule": "all 16 cells in the release are in the headline cohort",
        },
        "claims_tests": ["binary τ=30"],
        "type1": [{"test": "binary τ=30", "alpha": 0.05, "rate": 0.052, "B": 999,
                   "resolution_min": round(1 / 1000, 5), "split": "same-model"}],
        "annotation": {"manual_review_fraction": 0.41, "disagreement_rate": 0.06,
                       "subpopulation_headlines": [{"sub": "reviewed", "rho": 0.201},
                                                   {"sub": "classifier", "rho": 0.194}],
                       "size_predicts_outcome": False, "equal_weighted": 0.196},
        "budget": None,
        "attestations": [
            {"clause": "ERS-3", "by": "Fixture Maintainer", "role": "benchmark maintainer",
             "date": "2026-11-01", "evidence": "https://example.org/prereg/2026-11-01",
             "statement": "metric, threshold and cohort rules fixed before the first scored run"},
            {"clause": "ERS-5", "by": "Fixture Maintainer", "role": "benchmark maintainer",
             "date": "2026-12-06", "evidence": "https://example.org/repro/2026-12-06",
             "statement": "headline reproduced from the pinned commit to 0.002 absolute"},
            {"clause": "ERS-6", "by": "Fixture Maintainer", "role": "benchmark maintainer",
             "date": "2026-12-05", "evidence": "https://example.org/type1/2026-12-05",
             "statement": "Type-I table from the same-model split, B = 999"},
            {"clause": "ERS-7", "by": "Fixture Maintainer", "role": "benchmark maintainer",
             "date": "2026-12-05", "evidence": "https://example.org/annotation/2026-12-05",
             "statement": "41 % manual review; disagreement 6 %; subpopulations reported"},
        ],
    }

    acc = GOLD / "accepted"
    acc.mkdir(parents=True, exist_ok=True)
    (acc / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    with (acc / "trials.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["cell", "cluster_id", "trial_id", "outcome", "t_success", "t_end"])
        w.writeheader()
        w.writerows(rows)
    with (acc / "counts.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["cluster", "cell", "n", "successes"])
        for c in report["clusters"]:
            w.writerow([c["cluster"], c["cell"], c["n"], c["successes"]])

    # ---- rejected variants: each fails for exactly one clause ------------------
    import copy

    def variant(name, mutate):
        d = copy.deepcopy(report)
        mutate(d)
        p = GOLD / name
        p.mkdir(parents=True, exist_ok=True)
        (p / "report.json").write_text(json.dumps(d, indent=2) + "\n")
        for f in ("trials.csv", "counts.csv"):
            (p / f).write_text((acc / f).read_text())

    def budget_on_floor(d):
        """Rung C, no point estimates, and a sample-size recommendation built on k."""
        d["rung"]["claimed"] = "C"
        d["correlation"] = {"se_basis": "cluster", "floor_interval": [d["units"]["k"], d["units"]["N"]]}
        d["budget"] = {"claimed_episodes": 30, "uses": "floor",
                       "basis": "certified floor k = 480 episodes, so 30 episodes per cell is sufficient"}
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
            if c["cell"] == "smolwla/Towels" or c["cell"] == "smolvla/Towels":
                c["flag"] = None
        d["degenerate"]["flagged"] = [f for f in d["degenerate"]["flagged"] if f != "smolvla/Towels"]

    variant("rejected_budget_on_floor", budget_on_floor)
    variant("rejected_unit_confusion", unit_confusion)
    variant("rejected_missing_triple", missing_triple)
    variant("rejected_degenerate_unflagged", unflagged_degenerate)

    expected = {"accepted": "ACCEPTED", "rejected_budget_on_floor": "REJECTED",
                "rejected_unit_confusion": "REJECTED", "rejected_missing_triple": "REJECTED",
                "rejected_degenerate_unflagged": "REJECTED"}
    (GOLD / "expected.json").write_text(json.dumps(expected, indent=2) + "\n")
    print(f"wrote golden fixtures: N={N} clusters={report['units']['k']} "
          f"rho={pooled:.4f} [{lo:.3f}, {hi:.3f}] deff={deff:.3f} n_eff={n_eff:.1f} "
          f"flagged={flagged}")


if __name__ == "__main__":
    main()
