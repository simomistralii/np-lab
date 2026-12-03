import random

import pytest

np = pytest.importorskip("numpy")

from nplab import (tsp_held_karp, tsp_nearest_neighbor, tsp_two_opt, tour_cost, is_valid_tour,
                   mst_lower_bound, random_euclidean)
from nplab.ml import LearnedTSP, tsp_greedy_edge, build_tour, edge_features, evaluate_tsp


@pytest.fixture(scope="module")
def model():
    return LearnedTSP().fit(count=60, sizes=(7, 8), seed=1, epochs=40)


@pytest.mark.parametrize("n", range(1, 14))
def test_greedy_edge_valid(n):
    d = random_euclidean(n, seed=n)
    cost, tour = tsp_greedy_edge(d)
    assert is_valid_tour(d, tour) and tour_cost(d, tour) == cost


@pytest.mark.parametrize("seed", range(30))
def test_build_tour_valid_for_adversarial_edge_orders(seed):
    """Whatever order the model ranks edges in, the result must be a valid tour."""
    rng = random.Random(seed)
    n = rng.randint(2, 15)
    d = random_euclidean(n, seed=seed)
    edges = [(i, j) for i in range(n) for j in range(i + 1, n)]
    rng.shuffle(edges)
    assert is_valid_tour(d, build_tour(d, edges))


def test_edge_features_shape_and_finite():
    d = random_euclidean(9, seed=2)
    pairs, F = edge_features(d)
    assert len(pairs) == 36 and F.shape[0] == 36 and np.isfinite(F).all()
    assert all(i < j for i, j in pairs)


def test_edge_features_scale_free():
    d = random_euclidean(8, seed=3, size=100)
    big = [[10 * x for x in row] for row in d]
    assert np.allclose(edge_features(d)[1], edge_features(big)[1])


@pytest.mark.parametrize("n", range(1, 15))
def test_learned_tours_valid(model, n):
    d = random_euclidean(n, seed=100 + n)
    for polish in (False, True):
        cost, tour = model.solve(d, polish=polish)
        assert is_valid_tour(d, tour) and tour_cost(d, tour) == cost


@pytest.mark.parametrize("seed", range(15))
def test_learned_never_beats_optimum(model, seed):
    d = random_euclidean(8, seed=seed)
    opt = tsp_held_karp(d)[0]
    assert model.solve(d)[0] >= opt
    assert model.solve(d, polish=True)[0] >= opt


@pytest.mark.parametrize("seed", range(15))
def test_polish_never_worse(model, seed):
    d = random_euclidean(11, seed=seed)
    assert model.solve(d, polish=True)[0] <= model.solve(d)[0]


@pytest.mark.parametrize("seed", range(10))
def test_all_tours_respect_mst_lower_bound(model, seed):
    d = random_euclidean(14, seed=seed)
    lb = mst_lower_bound(d)
    assert model.solve(d)[0] >= lb and tsp_greedy_edge(d)[0] >= lb


def test_edge_probs_in_unit_interval(model):
    pairs, p = model.edge_probs(random_euclidean(10, seed=1))
    assert len(p) == len(pairs) and ((p >= 0) & (p <= 1)).all()


def test_training_deterministic():
    a = LearnedTSP().fit(count=20, sizes=(7,), seed=5, epochs=5)
    b = LearnedTSP().fit(count=20, sizes=(7,), seed=5, epochs=5)
    d = random_euclidean(9, seed=4)
    assert a.solve(d) == b.solve(d)


def test_evaluate_reports_gaps_that_are_nonnegative(model):
    r = evaluate_tsp(model, n_values=(8,), instances=4, large=(15,), large_instances=2)
    for row in r.values():
        for k, v in row.items():
            if k != "reference":
                assert v >= -1e-9
