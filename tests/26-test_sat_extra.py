import itertools
import random

import pytest

from nplab import (
    brute_force_sat,
    check_sat,
    count_models,
    dpll,
    parse_dimacs,
    random_ksat,
    to_dimacs,
    walksat,
)


def brute_count(clauses, n):
    return sum(
        all(any(bits[abs(lit) - 1] == (lit > 0) for lit in c) for c in clauses)
        for bits in itertools.product([False, True], repeat=n)
    )


@pytest.mark.parametrize("seed", range(40))
def test_dpll_matches_brute_force_on_random_3sat(seed):
    rng = random.Random(seed)
    n = rng.randint(3, 10)
    f = random_ksat(n, rng.randint(1, 5 * n), seed=seed)
    b, d = brute_force_sat(f), dpll(f)
    assert (b is None) == (d is None)
    if d is not None:
        assert check_sat(f, d)


@pytest.mark.parametrize("seed", range(25))
def test_count_models_matches_enumeration(seed):
    n = 2 + seed % 6
    f = random_ksat(n, 2 * n, k=2 if seed % 2 else 3, seed=seed)
    assert count_models(f) == brute_count(f, n)


def test_count_models_edge_cases():
    assert count_models([]) == 1
    assert count_models([[1], [-1]]) == 0
    assert count_models([[1, 2]]) == 3
    assert count_models([[3]]) == 4  # vars 1 and 2 are free


@pytest.mark.parametrize("seed", range(20))
def test_walksat_solutions_are_valid(seed):
    f = random_ksat(15, 40, seed=seed)  # ratio ~2.7, almost always satisfiable
    res = walksat(f, seed=seed)
    if res is not None:
        assert check_sat(f, res)
    elif dpll(f) is not None:
        pytest.fail("WalkSAT failed on a satisfiable easy instance")


def test_walksat_never_claims_sat_for_unsat():
    assert walksat([[1], [-1]], max_flips=50, restarts=2) is None


def test_random_ksat_shape():
    f = random_ksat(10, 25, k=3, seed=7)
    assert len(f) == 25
    for c in f:
        assert len(c) == 3 and len({abs(lit) for lit in c}) == 3
        assert all(1 <= abs(lit) <= 10 for lit in c)
    assert f == random_ksat(10, 25, k=3, seed=7)


def test_dimacs_roundtrip():
    f = random_ksat(8, 12, seed=3)
    assert parse_dimacs(to_dimacs(f)) == f


def test_dimacs_parse_comments_and_multiline():
    text = "c hello\np cnf 3 2\n1 -2\n0\n2 3 0\n"
    assert parse_dimacs(text) == [[1, -2], [2, 3]]


def test_pigeonhole_3_into_2_is_unsat():
    # variable p(i, j) = pigeon i in hole j, i in 1..3, j in 1..2 -> 2*(i-1)+j
    def v(i, j):
        return 2 * (i - 1) + j
    f = [[v(i, 1), v(i, 2)] for i in (1, 2, 3)]
    for j in (1, 2):
        for a, b in itertools.combinations((1, 2, 3), 2):
            f.append([-v(a, j), -v(b, j)])
    assert dpll(f) is None and brute_force_sat(f) is None
    assert count_models(f) == 0
