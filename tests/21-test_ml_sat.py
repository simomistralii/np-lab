import random

import pytest

np = pytest.importorskip("numpy")

from nplab import brute_force_sat, check_sat, dpll, random_ksat
from nplab.ml import (
    MLP,
    SolverSelector,
    Standardizer,
    dpll_counted,
    evaluate_selector,
    sat_features,
    strategy_costs,
    walksat_counted,
)
from nplab.ml.sat_select import FEATURE_NAMES, random_instance


@pytest.fixture(scope="module")
def selector():
    return SolverSelector().fit(count=250, seed=1, epochs=120)


def test_mlp_learns_separable_problem():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(400, 2))
    y = (X[:, 0] + X[:, 1] > 0).astype(int)
    m = MLP([2, 8, 2], seed=0)
    m.fit(X, y, epochs=60, lr=0.02)
    assert (m.predict_proba(X).argmax(axis=1) == y).mean() > 0.95


def test_mlp_is_deterministic():
    X = np.random.default_rng(1).normal(size=(50, 3))
    y = (X[:, 0] > 0).astype(int)
    a, b = MLP([3, 4, 2], seed=5), MLP([3, 4, 2], seed=5)
    a.fit(X, y, epochs=5, seed=2)
    b.fit(X, y, epochs=5, seed=2)
    assert np.allclose(a.logits(X), b.logits(X))


def test_mlp_probabilities_sum_to_one():
    m = MLP([3, 5, 4], seed=0)
    p = m.predict_proba(np.random.default_rng(0).normal(size=(10, 3)))
    assert np.allclose(p.sum(axis=1), 1)


def test_standardizer_zero_mean_unit_var():
    X = np.random.default_rng(0).normal(5, 3, size=(200, 4))
    Z = Standardizer().fit(X).transform(X)
    assert np.allclose(Z.mean(axis=0), 0, atol=1e-9) and np.allclose(Z.std(axis=0), 1, atol=1e-3)


def test_features_known_formula():
    f = dict(zip(FEATURE_NAMES, sat_features([[1, 2], [-1, 2], [-2, 3]])))
    assert f["n_vars"] == 3 and f["n_clauses"] == 3 and f["ratio"] == 1.0
    assert f["frac_binary"] == 1.0
    assert abs(f["mean_len"] - 2.0) < 1e-9


def test_features_empty_formula_does_not_crash():
    assert len(sat_features([])) == len(FEATURE_NAMES)


@pytest.mark.parametrize("seed", range(40))
def test_dpll_counted_matches_dpll(seed):
    rng = random.Random(seed)
    cl = random_instance(rng)
    a, nodes = dpll_counted(cl)
    ref = dpll(cl)
    assert (a is None) == (ref is None)
    assert nodes >= 1
    if a is not None:
        assert check_sat(cl, a)


@pytest.mark.parametrize("seed", range(40))
def test_walksat_counted_only_returns_valid_models(seed):
    cl = random_ksat(12, 30 + seed, 3, seed=seed)
    a, flips = walksat_counted(cl, seed=seed)
    assert 0 <= flips <= 300
    if a is not None:
        assert check_sat(cl, a)


def test_walksat_counted_trivial_cases():
    assert walksat_counted([])[0] == {}
    assert walksat_counted([[1], [-1]])[0] is None


@pytest.mark.parametrize("seed", range(30))
def test_strategy_costs_positive_and_walksat_includes_fallback(seed):
    cl = random_ksat(10, 60, 3, seed=seed)  # heavily over-constrained, usually UNSAT
    c = strategy_costs(cl, seed=seed)
    assert c["dpll"] >= 1 and c["walksat"] >= 0
    if dpll(cl) is None:
        assert c["walksat"] > 300  # walksat gave up, then paid for DPLL


@pytest.mark.parametrize("seed", range(60))
def test_selector_answers_always_correct(selector, seed):
    cl = random_instance(random.Random(1000 + seed))
    a, strategy, steps = selector.solve(cl, seed=seed)
    truth = dpll(cl)
    assert (a is None) == (truth is None)
    if a is not None:
        assert check_sat(cl, a)
    assert strategy in ("dpll", "walksat", "walksat->dpll") and steps >= 0


@pytest.mark.parametrize("seed", range(20))
def test_selector_correct_even_when_model_is_wrong(selector, seed):
    """A bad prediction may cost time, never correctness."""
    cl = random_ksat(9, 12 + 3 * seed, 3, seed=seed)
    for forced in ("dpll", "walksat"):
        selector.predict = lambda c, f=forced: f
        a, _, _ = selector.solve(cl)
        assert (a is None) == (brute_force_sat(cl) is None)
    del selector.predict


def test_selector_is_deterministic():
    a = SolverSelector().fit(count=80, seed=3, epochs=20)
    b = SolverSelector().fit(count=80, seed=3, epochs=20)
    cl = random_ksat(15, 60, 3, seed=9)
    assert a.predict(cl) == b.predict(cl)


def test_selector_heldout_invariants(selector):
    r = evaluate_selector(selector, count=80, seed=4242)
    assert r["oracle"] <= r["selector"]
    assert r["oracle"] <= min(r["dpll"], r["walksat"])
    assert r["selector"] <= max(r["dpll"], r["walksat"])
    assert r["accuracy"] > 0.6
