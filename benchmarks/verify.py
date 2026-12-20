"""Backtest: run every solver on many random instances and check that
  * exact solvers agree with each other,
  * every returned solution is valid,
  * heuristics never beat the optimum and stay inside their proven bounds.
Prints a summary table. Exits with status 1 on any violation.
Usage: python benchmarks/verify.py [--instances N]"""
import argparse
import random
import sys

from nplab import (
    brute_force_sat,
    check_sat,
    chromatic_number,
    count_models,
    cover_iff_independent,
    dpll,
    dpll_basic,
    graph_coloring,
    greedy_approx_bound,
    hamiltonian_cycle,
    is_hamiltonian_cycle,
    is_independent_set,
    is_proper_coloring,
    is_set_cover,
    is_valid_knapsack,
    is_valid_subset,
    is_valid_tour,
    is_vertex_cover,
    knapsack_brute_force,
    knapsack_dp,
    knapsack_greedy,
    max_clique,
    max_clique_brute_force,
    max_independent_set,
    max_independent_set_brute_force,
    mst_lower_bound,
    random_euclidean,
    random_graph,
    random_ksat,
    sat3_to_independent_set,
    set_cover_brute_force,
    set_cover_greedy,
    subset_sum_brute_force,
    subset_sum_count,
    subset_sum_dp,
    subset_sum_meet_in_middle,
    tour_cost,
    tsp_brute_force,
    tsp_held_karp,
    tsp_nearest_neighbor,
    tsp_two_opt,
    vertex_cover_2approx,
    vertex_cover_brute_force,
    walksat,
)


def positive_int(text):
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError(f"must be at least 1, got {value}")
    return value


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--instances", type=positive_int, default=100, help="instances per problem (at least 1)")
    N = ap.parse_args().instances
    failures, rows = [], []

    def check(name, cond, info=""):
        if not cond:
            failures.append(f"{name}: {info}")

    # SAT
    sat_n = walk_found = walk_sat_total = 0
    for s in range(N):
        n = 4 + s % 7
        f = random_ksat(n, int(n * (2 + (s % 5))), seed=s)  # ratios 2..6 cross the phase transition
        b, d = brute_force_sat(f), dpll(f)
        check("sat agree", (b is None) == (d is None), f"seed {s}")
        check("dpll_basic agree", (b is None) == (dpll_basic(f) is None), f"seed {s}")
        if d is not None:
            check("dpll valid", check_sat(f, d), f"seed {s}")
            sat_n += 1
            w = walksat(f, seed=s, max_flips=2000, restarts=3)
            walk_sat_total += 1
            if w is not None:
                check("walksat valid", check_sat(f, w), f"seed {s}")
                walk_found += 1
        else:
            check("walksat sound", walksat(f, seed=s, max_flips=200, restarts=1) is None, f"seed {s}")
            check("count unsat", count_models(f) == 0, f"seed {s}")
    rows.append(("SAT", N, f"{sat_n} satisfiable; WalkSAT solved {walk_found}/{walk_sat_total}"))

    # TSP
    ratios_nn, ratios_2o = [], []
    for s in range(N):
        n = 4 + s % 5
        d = random_euclidean(n, s)
        opt = tsp_held_karp(d)[0]
        check("tsp agree", opt == tsp_brute_force(d)[0], f"seed {s}")
        nn, two = tsp_nearest_neighbor(d), tsp_two_opt(d)
        for c, t in (nn, two):
            check("tsp valid", is_valid_tour(d, t) and tour_cost(d, t) == c, f"seed {s}")
            check("tsp >= opt", c >= opt, f"seed {s}")
        check("mst bound", mst_lower_bound(d) <= opt, f"seed {s}")
        if opt:
            ratios_nn.append(nn[0] / opt)
            ratios_2o.append(two[0] / opt)
    rows.append(("TSP", N, (f"avg ratio to optimum: nearest neighbor {sum(ratios_nn)/len(ratios_nn):.3f}, "
                            f"2-opt {sum(ratios_2o)/len(ratios_2o):.3f}")))

    # Subset sum
    for s in range(N):
        rng = random.Random(s)
        nums = [rng.randint(0, 30) for _ in range(rng.randint(0, 14))]
        t = rng.randint(0, 120)
        res = [f(nums, t) for f in (subset_sum_brute_force, subset_sum_dp, subset_sum_meet_in_middle)]
        check("subset agree", len({r is None for r in res}) == 1, f"seed {s}")
        check("subset valid", all(r is None or is_valid_subset(nums, r, t) for r in res), f"seed {s}")
        check("subset count", (subset_sum_count(nums, t) > 0) == (res[0] is not None), f"seed {s}")
    rows.append(("Subset sum", N, "brute force, DP, meet-in-the-middle, counter agree"))

    # Knapsack
    worst = 1.0
    for s in range(N):
        rng = random.Random(s)
        items = [(rng.randint(1, 12), rng.randint(1, 30)) for _ in range(rng.randint(0, 11))]
        cap = rng.randint(0, 40)
        vb, ib = knapsack_brute_force(items, cap)
        vd, idp = knapsack_dp(items, cap)
        check("knap agree", vb == vd, f"seed {s}")
        check("knap brute force valid", is_valid_knapsack(items, cap, ib), f"seed {s}")
        check("knap dp valid", is_valid_knapsack(items, cap, idp), f"seed {s}")
        g, ig = knapsack_greedy(items, cap)
        check("knap greedy bound", 2 * g >= vd, f"seed {s}")
        check("knap greedy valid", is_valid_knapsack(items, cap, ig), f"seed {s}")
        if vd:
            worst = min(worst, g / vd)
    rows.append(("Knapsack", N, f"greedy worst ratio {worst:.3f} (proven bound 0.5)"))

    # Graphs
    for s in range(N):
        rng = random.Random(s)
        n = rng.randint(1, 9)
        edges = random_graph(n, 0.4, seed=s)[1]
        opt, ap2 = vertex_cover_brute_force(n, edges), vertex_cover_2approx(n, edges)
        check("vc valid", is_vertex_cover(edges, opt) and is_vertex_cover(edges, ap2), f"seed {s}")
        check("vc bound", len(opt) <= len(ap2) <= 2 * len(opt), f"seed {s}")
        check("clique", len(max_clique(n, edges)) == len(max_clique_brute_force(n, edges)), f"seed {s}")
        k = chromatic_number(n, edges)
        col = graph_coloring(n, edges, k)
        check("coloring", col is not None and is_proper_coloring(edges, col), f"seed {s}")
        check("coloring tight", k == 1 or graph_coloring(n, edges, k - 1) is None, f"seed {s}")
    rows.append(("Graphs", N, "vertex cover (exact + 2-approx), max clique, coloring"))

    # Independent set + Hamiltonian cycle
    for s in range(N):
        rng = random.Random(s)
        n = rng.randint(0, 10)
        edges = random_graph(n, 0.45, seed=s)[1]
        a, b = max_independent_set(n, edges), max_independent_set_brute_force(n, edges)
        check("indep agree", len(a) == len(b), f"seed {s}")
        check("indep valid", is_independent_set(edges, a), f"seed {s}")
        cyc = hamiltonian_cycle(n, edges)
        check("hamilton valid", cyc is None or is_hamiltonian_cycle(n, edges, cyc), f"seed {s}")
        check("cover<->indep", cover_iff_independent(n, edges, [v for v in range(n) if v % 2 == 0]),
              f"seed {s}")
    rows.append(("Indep. set + Hamilton", N, "cross-checked against brute force and complement clique"))

    # Set cover
    for s in range(N):
        rng = random.Random(s)
        u = rng.randint(1, 9)
        m = rng.randint(1, 8)
        subs = [sorted({rng.randrange(u) for _ in range(rng.randint(1, u))}) for _ in range(m)]
        exact, greedy = set_cover_brute_force(u, subs), set_cover_greedy(u, subs)
        check("cover agree", (exact is None) == (greedy is None), f"seed {s}")
        if exact is not None:
            check("cover valid", is_set_cover(u, subs, greedy), f"seed {s}")
            check("cover bound", len(greedy) <= len(exact) * greedy_approx_bound(u, subs) + 1e-9,
                  f"seed {s}")
    rows.append(("Set cover", N, "exact vs greedy, greedy inside proven ln(n) bound"))

    # Reduction: 3-SAT -> independent set
    reduction_n = max(1, N // 2)  # the reduction is slower; half as many, but never none
    for s in range(reduction_n):
        f = random_ksat(3 + s % 4, 2 + s % 5, k=3, seed=s)
        gn, redges, k = sat3_to_independent_set(f)
        sat = brute_force_sat(f) is not None
        check("sat3->indep", (len(max_independent_set(gn, redges)) >= k) == sat, f"seed {s}")
    rows.append(("Reduction 3SAT->IS", reduction_n, "satisfiability matches independent-set answer"))

    w = max(len(r[0]) for r in rows)
    print(f"{'problem':<{w}}  instances  result")
    for name, n, info in rows:
        print(f"{name:<{w}}  {n:>9}  {info}")
    if failures:
        print(f"\nFAILED: {len(failures)} violation(s)")
        for f in failures[:20]:
            print(" -", f)
        return 1
    print("\nAll checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
