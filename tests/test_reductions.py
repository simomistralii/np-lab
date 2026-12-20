"""Reductions must preserve the answer exactly, on both sides."""
import random
from itertools import combinations

import pytest

from nplab import (
    brute_force_sat,
    check_sat,
    cover_iff_independent,
    dpll,
    independent_set_complement,
    is_independent_set,
    is_vertex_cover,
    max_independent_set,
    max_independent_set_brute_force,
    random_ksat,
    sat3_to_independent_set,
    sat3_to_subset_sum,
    sat_to_3sat,
    subset_sum_meet_in_middle,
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


def test_sat_to_3sat_preserves_satisfiability_on_random_formulas():
    """Any CNF becomes exactly-3-literal clauses, and the answer is unchanged."""
    for seed in range(20):
        rng = random.Random(seed)
        n = rng.randint(1, 8)
        clauses = []
        for _ in range(rng.randint(1, 10)):
            width = rng.randint(1, 6)
            clauses.append([rng.choice([1, -1]) * rng.randint(1, n) for _ in range(width)])
        converted = sat_to_3sat(clauses)
        assert all(len(c) == 3 for c in converted)
        model = dpll(converted)
        original = dpll(clauses)
        assert (model is None) == (original is None), clauses
        if model is not None:
            restricted = {v: val for v, val in model.items() if v <= n}
            assert check_sat(clauses, restricted), clauses


def test_sat_to_3sat_keeps_short_clauses_and_splits_long_ones():
    assert sat_to_3sat([[1]]) == [[1, 1, 1]]
    assert sat_to_3sat([[1, 2]]) == [[1, 1, 2]]
    assert sat_to_3sat([[1, 2, 3]]) == [[1, 2, 3]]
    assert sat_to_3sat([[1, 2, 3, 4]]) == [[1, 2, 5], [-5, 3, 4]]
    assert sat_to_3sat([[1, 2, 3, 4, 5]]) == [[1, 2, 6], [-6, 3, 7], [-7, 4, 5]]


def test_sat_to_3sat_refuses_the_empty_clause():
    with pytest.raises(ValueError, match="empty clause"):
        sat_to_3sat([[1], []])


def test_sat3_to_subset_sum_preserves_the_answer():
    for seed in range(15):
        rng = random.Random(seed)
        n = rng.randint(1, 5)
        clauses = [[rng.choice([1, -1]) * rng.randint(1, n) for _ in range(3)]
                   for _ in range(rng.randint(1, 4))]
        numbers, target, pairs = sat3_to_subset_sum(clauses)
        subset = subset_sum_meet_in_middle(numbers, target)
        satisfiable = dpll(clauses) is not None
        assert (subset is not None) == satisfiable, clauses
        if subset is not None:
            assert sum(subset) == target
            chosen = list(subset)
            model = {}
            for v, (t_index, _f_index) in enumerate(pairs, start=1):
                if numbers[t_index] in chosen:
                    model[v] = True
                    chosen.remove(numbers[t_index])
                else:
                    model[v] = False
            assert check_sat(clauses, model), clauses


def test_sat3_to_subset_sum_builds_the_expected_digits():
    numbers, target, pairs = sat3_to_subset_sum([[1, 2, 3]])
    assert target == 1113  # 1 in each of the three variable digits, 3 in the clause digit
    assert numbers == [1001, 1000, 101, 100, 11, 10, 1, 1]
    assert pairs == [(0, 1), (2, 3), (4, 5)]


def test_sat3_to_subset_sum_needs_three_literals_per_clause():
    with pytest.raises(ValueError, match="exactly 3 literals"):
        sat3_to_subset_sum([[1, 2]])
