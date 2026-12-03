"""Command line: python -m nplab {sat,tsp,subset-sum} ..."""
import argparse
import sys

from . import (
    check_sat,
    dpll,
    parse_dimacs,
    random_euclidean,
    subset_sum_dp,
    subset_sum_meet_in_middle,
    tsp_held_karp,
    tsp_nearest_neighbor,
    tsp_two_opt,
    walksat,
)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="nplab", description="np-lab solvers (not a P vs NP proof).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sat", help="solve a DIMACS CNF file")
    s.add_argument("file")
    s.add_argument("--local-search", action="store_true", help="use WalkSAT (incomplete: UNKNOWN does not prove UNSAT)")
    t = sub.add_parser("tsp", help="random Euclidean TSP")
    t.add_argument("--n", type=int, default=10)
    t.add_argument("--seed", type=int, default=0)
    u = sub.add_parser("subset-sum", help="subset sum")
    u.add_argument("nums", type=int, nargs="+")
    u.add_argument("--target", type=int, required=True)
    a = ap.parse_args(argv)

    if a.cmd == "sat":
        with open(a.file) as f:
            clauses = parse_dimacs(f.read())
        res = walksat(clauses) if a.local_search else dpll(clauses)
        if res is None:
            print("UNSAT" if not a.local_search else "UNKNOWN (local search found nothing)")
            return 1 if not a.local_search else 2
        assert check_sat(clauses, res)
        print("SAT")
        print(" ".join(str(v if val else -v) for v, val in sorted(res.items())) + " 0")
    elif a.cmd == "tsp":
        d = random_euclidean(a.n, a.seed)
        nn, two = tsp_nearest_neighbor(d)[0], tsp_two_opt(d)[0]
        print(f"nearest neighbor: {nn}\n2-opt:            {two}")
        if a.n <= 15:
            print(f"optimal (Held-Karp): {tsp_held_karp(d)[0]}")
    else:
        solver = subset_sum_meet_in_middle if len(a.nums) <= 40 else subset_sum_dp
        res = solver(a.nums, a.target)
        print("no subset" if res is None else f"subset: {res}")
        return 0 if res is not None else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
