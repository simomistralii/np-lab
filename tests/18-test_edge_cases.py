"""Systematic edge cases: empty graphs, n=0/1, empty clause lists, trivial
inputs. Behavior should be consistent across solvers of the same problem, and
structurally invalid inputs should raise ValueError."""
import pytest

from nplab import *

# ---- SAT ----

def test_empty_formula_is_sat():
    assert dpll([]) == {}
    assert dpll_basic([]) == {}
    assert brute_force_sat([]) == {}
    assert walksat([]) == {}
    assert count_models([]) == 1
    assert check_sat([], {})


def test_empty_clause_is_unsat():
    # An empty clause can never be satisfied.
    assert dpll([[]]) is None
    assert dpll_basic([[]]) is None
    assert brute_force_sat([[]]) is None
    assert count_models([[]]) == 0


def test_single_unit_clauses():
    assert dpll([[1]]) == {1: True}
    assert dpll([[-1]]) == {1: False}
    assert dpll([[1], [-1]]) is None
    assert dpll_basic([[1], [-1]]) is None


def test_sat_rejects_bad_literals():
    for bad in ([[0]], [["1"]], [[True]], [[1.5]]):
        with pytest.raises(ValueError):
            dpll(bad)
        with pytest.raises(ValueError):
            brute_force_sat(bad)


def test_dimacs_roundtrip_trivial():
    assert parse_dimacs(to_dimacs([])) == []
    assert parse_dimacs("p cnf 1 1\n1 0\n") == [[1]]
    assert to_dimacs(parse_dimacs(to_dimacs([[1, -2], [3]]))) == to_dimacs([[1, -2], [3]])


# ---- TSP ----

def test_tsp_single_city():
    d = [[0]]
    assert tsp_brute_force(d) == (0, [0, 0])
    assert tsp_held_karp(d) == (0, [0, 0])
    assert tsp_nearest_neighbor(d) == (0, [0, 0])
    assert tsp_two_opt(d) == (0, [0, 0])
    assert mst_lower_bound(d) == 0
    assert is_valid_tour(d, [0, 0])


def test_tsp_two_and_three_cities():
    for n in (2, 3):
        d = random_euclidean(n, seed=n)
        for solver in (tsp_brute_force, tsp_held_karp, tsp_nearest_neighbor, tsp_two_opt):
            cost, tour = solver(d)
            assert is_valid_tour(d, tour)
            assert tour_cost(d, tour) == cost
        assert tsp_held_karp(d)[0] == tsp_brute_force(d)[0]


def test_tsp_asymmetric():
    d = [[0, 1, 9], [9, 0, 1], [1, 9, 0]]
    assert tsp_held_karp(d)[0] == tsp_brute_force(d)[0] == 3
    d2 = [[0, 5, 1], [1, 0, 5], [5, 1, 0]]
    assert tsp_held_karp(d2)[0] == tsp_brute_force(d2)[0] == 3


def test_tsp_rejects_bad_matrix():
    with pytest.raises(ValueError):
        tsp_held_karp([])
    with pytest.raises(ValueError):
        tsp_held_karp([[0, 1], [1]])  # ragged
    with pytest.raises(ValueError):
        tsp_brute_force([[0, 1, 2], [1, 0, 3]])  # not square


# ---- subset sum ----

def test_subset_sum_trivial():
    for solver in (subset_sum_brute_force, subset_sum_dp, subset_sum_meet_in_middle):
        assert solver([], 0) == []
        assert solver([], 5) is None
        assert solver([0], 0) is not None
    assert subset_sum_count([], 0) == 1
    assert subset_sum_count([], 1) == 0
    assert subset_sum_count([0], 0) == 2  # take it or not


def test_subset_sum_rejects_negatives():
    for solver in (subset_sum_brute_force, subset_sum_dp, subset_sum_meet_in_middle):
        with pytest.raises(ValueError):
            solver([-1], 0)
        with pytest.raises(ValueError):
            solver([1], -1)
    with pytest.raises(ValueError):
        subset_sum_count([1.5], 1)


# ---- knapsack ----

def test_knapsack_trivial():
    assert knapsack_brute_force([], 10) == (0, [])
    assert knapsack_dp([], 10) == (0, [])
    assert knapsack_greedy([], 10) == (0, [])
    assert knapsack_dp([(5, 10)], 0) == (0, [])
    assert knapsack_dp([(0, 7)], 0) == (7, [0])  # zero-weight item always fits


def test_knapsack_rejects_bad_items():
    for solver in (knapsack_brute_force, knapsack_dp, knapsack_greedy):
        with pytest.raises(ValueError):
            solver([(-1, 5)], 10)
        with pytest.raises(ValueError):
            solver([(1, 5)], -1)


# ---- graphs ----

def test_empty_graph():
    assert vertex_cover_brute_force(0, []) == []
    assert vertex_cover_brute_force(5, []) == []
    assert vertex_cover_2approx(5, []) == []
    assert max_clique(0, []) == []
    assert max_clique(5, []) == [0]
    assert max_independent_set(5, []) == [0, 1, 2, 3, 4]
    assert max_independent_set(0, []) == []
    assert chromatic_number(0, []) == 0
    assert chromatic_number(5, []) == 1
    assert graph_coloring(0, [], 1) == []
    assert hamiltonian_cycle(0, []) is None
    assert hamiltonian_cycle(1, []) == [0, 0]
    assert complement_edges(3, []) == [(0, 1), (0, 2), (1, 2)]


def test_graph_rejects_bad_edges():
    with pytest.raises(ValueError):
        vertex_cover_brute_force(2, [(0, 2)])  # vertex out of range
    with pytest.raises(ValueError):
        max_clique(2, [(0, 0)])  # self-loop
    with pytest.raises(ValueError):
        hamiltonian_cycle(-1, [])
    with pytest.raises(ValueError):
        graph_coloring(3, [], -1)


def test_hamiltonian_small():
    tri = [(0, 1), (1, 2), (2, 0)]
    cyc = hamiltonian_cycle(3, tri)
    assert cyc is not None and is_hamiltonian_cycle(3, tri, cyc)
    path = [(0, 1), (1, 2)]  # no cycle exists
    assert hamiltonian_cycle(3, path) is None


# ---- set cover ----

def test_set_cover_trivial():
    assert set_cover_brute_force(0, []) == []
    assert set_cover_greedy(0, []) == []
    assert set_cover_brute_force(3, [{0}, {1}]) is None  # 2 uncovered
    assert set_cover_greedy(3, [{0}, {1}]) is None
    assert set_cover_brute_force(2, [{0, 1}]) == [0]
    assert is_set_cover(2, [{0, 1}], [0])
    with pytest.raises(ValueError):
        set_cover_greedy(2, [{0, 5}])


# ---- reductions ----

def test_reduction_rejects_non_3cnf():
    with pytest.raises(ValueError):
        sat3_to_independent_set([[1, 2]])
    with pytest.raises(ValueError):
        vertex_cover_complement(2, [(0, 1)], [3])
