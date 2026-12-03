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


def test_luby_sequence():
    from nplab.cdcl import _luby

    assert [_luby(i) for i in range(1, 16)] == [1, 1, 2, 1, 1, 2, 4, 1, 1, 2, 1, 1, 2, 4, 8]


def test_restarts_and_clause_deletion_fire_and_stay_correct(monkeypatch):
    # tiny intervals force many restarts and database reductions
    import importlib

    m = importlib.import_module("nplab.cdcl")

    monkeypatch.setattr(m, "_RESTART_UNIT", 2)
    monkeypatch.setattr(m, "_REDUCE_FIRST", 5)
    monkeypatch.setattr(m, "_REDUCE_STEP", 3)
    seen_deleted = 0
    for seed in range(40):
        f = random_ksat(40, 170, seed=seed)
        r, stats = m.cdcl(f, return_stats=True)
        seen_deleted += stats["deleted"]
        assert stats["restarts"] >= 0
        assert (r is None) == (dpll(f) is None)
        if r is not None:
            assert check_sat(f, r)
    assert seen_deleted > 0
    res, stats = m.cdcl(pigeonhole(6), return_stats=True)
    assert res is None and stats["restarts"] > 0 and stats["deleted"] > 0


def test_pigeonhole_six_is_fast_and_unsat():
    import time

    t = time.time()
    assert cdcl(pigeonhole(6)) is None
    assert time.time() - t < 5


def test_larger_random_agree_with_dpll():
    for seed in range(8):
        f = random_ksat(60, 256, seed=100 + seed)
        r = cdcl(f)
        assert (r is None) == (dpll(f) is None)
        if r is not None:
            assert check_sat(f, r)
