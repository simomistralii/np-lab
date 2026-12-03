import random

import pytest

from nplab import (
    is_valid_tour,
    mst_lower_bound,
    random_euclidean,
    tour_cost,
    tsp_brute_force,
    tsp_held_karp,
    tsp_nearest_neighbor,
    tsp_two_opt,
)


@pytest.mark.parametrize("seed", range(20))
def test_two_opt_valid_and_not_worse_than_nn(seed):
    d = random_euclidean(9, seed)
    nn_cost, _nn_tour = tsp_nearest_neighbor(d)
    cost, tour = tsp_two_opt(d)
    assert is_valid_tour(d, tour)
    assert tour_cost(d, tour) == cost
    assert cost <= nn_cost


@pytest.mark.parametrize("seed", range(20))
def test_heuristics_never_beat_optimum(seed):
    d = random_euclidean(8, seed)
    opt = tsp_held_karp(d)[0]
    assert tsp_two_opt(d)[0] >= opt
    assert tsp_nearest_neighbor(d)[0] >= opt


@pytest.mark.parametrize("seed", range(20))
def test_mst_is_lower_bound_on_symmetric_instances(seed):
    d = random_euclidean(8, seed)
    assert mst_lower_bound(d) <= tsp_held_karp(d)[0]


@pytest.mark.parametrize("seed", range(15))
def test_exact_solvers_agree_on_asymmetric_matrices(seed):
    rng = random.Random(seed)
    n = rng.randint(2, 7)
    d = [[0 if i == j else rng.randint(1, 40) for j in range(n)] for i in range(n)]
    assert tsp_brute_force(d)[0] == tsp_held_karp(d)[0]
    cost, tour = tsp_held_karp(d)
    assert is_valid_tour(d, tour) and tour_cost(d, tour) == cost


def test_two_opt_small_sizes():
    for n in (1, 2, 3):
        d = random_euclidean(n, 1)
        assert tsp_two_opt(d)[0] == tsp_brute_force(d)[0]


def test_is_valid_tour():
    d = random_euclidean(4, 0)
    assert is_valid_tour(d, [0, 1, 2, 3, 0])
    assert not is_valid_tour(d, [0, 1, 2, 0])
    assert not is_valid_tour(d, [0, 1, 1, 3, 0])
    assert not is_valid_tour(d, [*[1, 0, 2, 3, 1][:4], 0])


def test_random_euclidean_properties():
    d = random_euclidean(12, 5)
    assert all(d[i][i] == 0 for i in range(12))
    assert all(d[i][j] == d[j][i] for i in range(12) for j in range(12))
    assert d == random_euclidean(12, 5)
