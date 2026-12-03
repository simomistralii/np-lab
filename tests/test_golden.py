"""Golden tests: fixed instances with known answers, so a regression can never
hide behind "the other solver changed too"."""
from nplab import (
    chromatic_number,
    count_models,
    dpll,
    hamiltonian_cycle,
    is_hamiltonian_cycle,
    knapsack_dp,
    max_clique,
    max_independent_set,
    parse_dimacs,
    set_cover_brute_force,
    subset_sum_count,
    subset_sum_dp,
    to_dimacs,
    tsp_brute_force,
    tsp_held_karp,
    vertex_cover_brute_force,
)

DIMACS_PHP32 = """c 3 pigeons, 2 holes: unsatisfiable
p cnf 6 9
1 2 0
3 4 0
5 6 0
-1 -3 0
-1 -5 0
-3 -5 0
-2 -4 0
-2 -6 0
-4 -6 0
"""

MATRIX4 = [[0, 10, 15, 20], [10, 0, 35, 25], [15, 35, 0, 30], [20, 25, 30, 0]]
HOUSE = [(0, 1), (1, 2), (2, 3), (3, 0), (0, 2)]  # square with one diagonal


def test_pigeonhole_3_2_is_unsat():
    f = parse_dimacs(DIMACS_PHP32)
    assert dpll(f) is None
    assert count_models(f) == 0


def test_dimacs_golden_roundtrip():
    f = [[1, -2, 3], [-1, -3], [2]]
    text = "p cnf 3 3\n1 -2 3 0\n-1 -3 0\n2 0\n"
    assert to_dimacs(f) == text
    assert parse_dimacs(text) == f


def test_tsp_golden():
    assert tsp_held_karp(MATRIX4)[0] == 80
    assert tsp_brute_force(MATRIX4)[0] == 80


def test_graph_golden():
    assert max_clique(4, HOUSE) == [0, 1, 2]
    assert chromatic_number(4, HOUSE) == 3
    assert len(vertex_cover_brute_force(4, HOUSE)) == 2
    assert len(max_independent_set(4, HOUSE)) == 2
    cyc = hamiltonian_cycle(4, HOUSE)
    assert cyc is not None and is_hamiltonian_cycle(4, HOUSE, cyc)


def test_knapsack_golden():
    assert knapsack_dp([(2, 3), (3, 4), (4, 5), (5, 6)], 10) == (13, [0, 1, 3])


def test_subset_sum_golden():
    assert subset_sum_dp([3, 34, 4, 12, 5, 2], 9) == [4, 5]
    assert subset_sum_count([1, 2, 3], 3) == 2  # {1,2} and {3}


def test_set_cover_golden():
    subs = [{0, 1, 2}, {2, 3}, {3, 4}, {0, 4}]
    assert len(set_cover_brute_force(5, subs)) == 2
