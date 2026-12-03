"""The improved DPLL (pure-literal elimination + Jeroslow-Wang branching) must
agree with brute force and with the kept simple version on every instance."""
import random

from nplab import (
    brute_force_sat,
    check_sat,
    count_models,
    dpll,
    dpll_basic,
)


def rand_cnf(n, m, rng, k=3):
    return [[rng.choice([-1, 1]) * rng.randint(1, n) for _ in range(k)] for _ in range(m)]


def test_improved_agrees_with_brute_force():
    rng = random.Random(42)
    for _ in range(300):
        f = rand_cnf(rng.randint(1, 9), rng.randint(0, 45), rng, k=rng.randint(1, 3))
        b, d, s = brute_force_sat(f), dpll(f), dpll_basic(f)
        assert (b is None) == (d is None) == (s is None)
        if d is not None:
            assert check_sat(f, d)
            assert check_sat(f, s)


def test_pure_literal_formula():
    # x1 appears only positive, x2 only negative: pure-literal rule solves it.
    f = [[1, -2], [1, 3], [-2, 3]]
    a = dpll(f)
    assert a is not None and check_sat(f, a)


def test_pigeonhole_unsat():
    # 3 pigeons, 2 holes: unsatisfiable. Improved DPLL must still prove UNSAT.
    def php(birds, holes):
        clauses = []
        for b in range(birds):
            clauses.append([b * holes + h + 1 for h in range(holes)])
        for b1 in range(birds):
            for b2 in range(b1 + 1, birds):
                for h in range(holes):
                    clauses.append([-(b1 * holes + h + 1), -(b2 * holes + h + 1)])
        return clauses
    assert dpll(php(3, 2)) is None
    assert dpll(php(4, 3)) is None
    assert dpll(php(2, 3)) is not None


def test_known_counts():
    assert count_models([[1]]) == 1
    assert count_models([[1, 2]]) == 3
    assert count_models([[1], [2]]) == 1
    assert count_models([[1, 2], [-1, -2]]) == 2
