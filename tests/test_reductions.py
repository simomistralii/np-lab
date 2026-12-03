"""Reductions must preserve the answer exactly, on both sides."""
import random
from itertools import combinations

from nplab import (
    brute_force_sat,
    cover_iff_independent,
    independent_set_complement,
    is_independent_set,
    is_vertex_cover,
    max_independent_set,
    max_independent_set_brute_force,
    random_ksat,
    sat3_to_independent_set,
    vertex_cover_brute_force,
    vertex_cover_complement,
)


def rand_graph(n, p, rng):
    return [(u, v) for u, v in combinations(range(n), 2) if rng.random() < p]


def test_vertex_cover_independent_set_complement():
    rng = random.Random(23)
    for _ in range(200):
        n = rng.randint(0, 9)
        edges = rand_graph(n, rng.random(), rng)
        for r in range(n + 1):
            subset = list(range(r))  # deterministic spread of candidate subsets
            assert cover_iff_independent(n, edges, subset)
        # minimum cover size + maximum independent set size == n
        vc = vertex_cover_brute_force(n, edges)
        iset = max_independent_set_brute_force(n, edges)
        assert len(vc) + len(iset) == n
        # and the complements are valid witnesses on both sides
        assert is_independent_set(edges, vertex_cover_complement(n, edges, vc))
        assert is_vertex_cover(edges, independent_set_complement(n, edges, iset))


def test_sat3_reduction_equivalence():
    rng = random.Random(29)
    for _ in range(60):
        n_vars = rng.randint(3, 6)
        m = rng.randint(1, 6)
        f = random_ksat(n_vars, m, k=3, seed=rng.randrange(10**6))
        gn, edges, k = sat3_to_independent_set(f)
        assert gn == 3 * m and k == m
        sat = brute_force_sat(f) is not None
        indep = len(max_independent_set(gn, edges)) >= k
        assert sat == indep, f"reduction mismatch on {f}"


def test_sat3_reduction_directions():
    sat_f = [[1, 2, 3]]           # one clause: satisfiable
    unsat_f = [[1, 1, 1], [-1, -1, -1]]  # x and NOT x: unsatisfiable
    for f, expect in ((sat_f, True), (unsat_f, False)):
        gn, edges, k = sat3_to_independent_set(f)
        assert (len(max_independent_set(gn, edges)) >= k) == expect
