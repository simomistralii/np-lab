import random

import pytest

from nplab import brute_force_sat, check_sat, dpll, random_ksat
from nplab.cdcl import cdcl
from nplab.families import pigeonhole, planted_ksat, xor_chain


def test_trivial_cases():
    assert cdcl([]) == {}
    assert cdcl([[]]) is None
    assert cdcl([[1], [-1]]) is None
    assert cdcl([[1, -1]]) == {1: False} or check_sat([[1, -1]], cdcl([[1, -1]]))
    assert cdcl([[1, 1, 2]]) is not None


def test_invalid_literal():
    with pytest.raises(ValueError):
        cdcl([[0]])


def test_agrees_with_brute_force_and_dpll_on_random():
    for seed in range(300):
        rng = random.Random(seed)
        n = rng.randint(1, 9)
        m = rng.randint(0, 5 * n)
        f = random_ksat(n, m, k=rng.randint(1, 3), seed=seed)
        r = cdcl(f)
        assert (r is None) == (brute_force_sat(f) is None) == (dpll(f) is None)
        if r is not None:
            assert check_sat(f, r)
            assert set(r) == set(range(1, max((abs(x) for c in f for x in c), default=0) + 1))


def test_hard_threshold_instances():
    for seed in range(15):
        f = random_ksat(30, 128, seed=seed)
        r = cdcl(f)
        assert (r is None) == (dpll(f) is None)
        if r is not None:
            assert check_sat(f, r)


def test_pigeonhole_unsat_and_learns():
    res, stats = cdcl(pigeonhole(4), return_stats=True)
    assert res is None
    assert stats["conflicts"] > 0 and stats["learned"] > 0


def test_planted_is_sat():
    f, model = planted_ksat(40, 160, seed=3)
    assert check_sat(f, model)
    r = cdcl(f)
    assert r is not None and check_sat(f, r)


def test_xor_chain():
    assert cdcl(xor_chain(9, satisfiable=False)) is None
    for n in (2, 5, 8):
        r = cdcl(xor_chain(n, satisfiable=True))
        assert r is not None and check_sat(xor_chain(n, True), r)
