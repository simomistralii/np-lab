"""Held-out benchmark of the learned components against classical baselines.

    python benchmarks/ai_benchmark.py            # full run (about a minute)
    python benchmarks/ai_benchmark.py --quick    # CI-sized run

Exits non-zero if any correctness check fails (wrong SAT/UNSAT answer, invalid tour,
tour below the proven lower bound). It does NOT fail when the learned model loses to a
baseline: those results are reported as they are."""
import argparse
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from nplab import (
    check_sat,
    dpll,
    is_valid_tour,
    mst_lower_bound,
    random_euclidean,
    tour_cost,
)
from nplab.ml import LearnedTSP, SolverSelector, evaluate_selector, evaluate_tsp
from nplab.ml.sat_select import random_instance


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    q = a.quick

    print("## Learned SAT solver selection (held-out, step counts, lower is better)\n")
    sel = SolverSelector().fit(count=200 if q else 800, seed=0, epochs=100 if q else 200)
    r = evaluate_selector(sel, count=60 if q else 300)
    print("| strategy | total steps |\n|---|---|")
    for k in ("dpll", "walksat", "selector", "oracle"):
        label = {"dpll": "always DPLL", "walksat": "always WalkSAT (DPLL fallback)",
                 "selector": "learned selector", "oracle": "oracle (best per instance)"}[k]
        print(f"| {label} | {r[k]} |")
    print(f"\nSelector picked the cheapest strategy on {r['accuracy']:.0%} of held-out formulas.")

    rng = random.Random(99)
    sat_bad = 0
    for i in range(40 if q else 200):
        cl = random_instance(rng)
        ans, _, _ = sel.solve(cl, seed=i)
        truth = dpll(cl)
        ok = (ans is None) == (truth is None) and (ans is None or check_sat(cl, ans))
        sat_bad += not ok
    print(f"Correctness check: {sat_bad} wrong answers out of {40 if q else 200} formulas.\n")

    print("## Learned TSP edge scoring (held-out, mean excess over reference, lower is better)\n")
    m = LearnedTSP().fit(count=150 if q else 600, epochs=100 if q else 300)
    res = evaluate_tsp(m, n_values=(10, 12), instances=10 if q else 30,
                       large=(40,), large_instances=4 if q else 10)
    cols = ["nearest_neighbor", "greedy_edge", "learned", "two_opt", "learned+2opt"]
    print("| n | reference | " + " | ".join(cols) + " |\n|---|---|" + "---|" * len(cols))
    for n, row in res.items():
        print(f"| {n} | {row['reference']} | " + " | ".join(f"{row[c]:.1%}" for c in cols) + " |")
    tsp_bad = 0
    for s in range(20):
        d = random_euclidean(14, seed=s)
        c, t = m.solve(d, polish=True)
        tsp_bad += not (is_valid_tour(d, t) and tour_cost(d, t) == c and c >= mst_lower_bound(d))
    print(f"\nCorrectness check: {tsp_bad} invalid tours out of 20.")
    # Either check failing fails the run: CI relies on the exit code, not on someone reading the log.
    return 1 if sat_bad or tsp_bad else 0


if __name__ == "__main__":
    sys.exit(main())
