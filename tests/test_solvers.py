import random

from nplab import *


def sat_ok(clauses, a):
    return all(any(a[abs(lit)] == (lit > 0) for lit in c) for c in clauses)


def rand_cnf(n, m, rng):
    return [[rng.choice([-1, 1]) * rng.randint(1, n) for _ in range(3)] for _ in range(m)]


def test_sat_agree():
    rng = random.Random(1)
    for _ in range(200):
        f = rand_cnf(8, rng.randint(5, 45), rng)
        b, d = brute_force_sat(f), dpll(f)
        assert (b is None) == (d is None)
        if d:
            assert sat_ok(f, d)


def test_sat_unsat():
    assert dpll([[1], [-1]]) is None
    assert brute_force_sat([[1], [-1]]) is None


def rand_d(n, rng):
    return [[0 if i == j else rng.randint(1, 50) for j in range(n)] for i in range(n)]


def test_tsp_exact_agree():
    rng = random.Random(2)
    for n in range(2, 8):
        d = rand_d(n, rng)
        cb, _tb = tsp_brute_force(d)
        ch, th = tsp_held_karp(d)
        assert cb == ch
        assert sorted(th[:-1]) == list(range(n)) and th[0] == th[-1] == 0
        assert sum(d[a][b] for a, b in zip(th, th[1:])) == ch
        assert tsp_nearest_neighbor(d)[0] >= cb


def test_subset_sum_agree():
    rng = random.Random(3)
    for _ in range(300):
        nums = [rng.randint(1, 30) for _ in range(rng.randint(1, 12))]
        t = rng.randint(0, 100)
        res = [f(nums, t) for f in (subset_sum_brute_force, subset_sum_dp, subset_sum_meet_in_middle)]
        assert len({r is None for r in res}) == 1
        for r in res:
            if r is not None:
                assert sum(r) == t
                c = list(nums)
                for x in r:
                    c.remove(x)


def test_edge_cases():
    assert dpll([]) == {} and brute_force_sat([]) == {}
    assert tsp_held_karp([[0]]) == (0, [0, 0])
    assert tsp_brute_force([[0]]) == (0, [0, 0])
    assert subset_sum_dp([], 0) == [] and subset_sum_dp([], 1) is None
    assert subset_sum_meet_in_middle([5], 5) == [5]
    assert subset_sum_brute_force([3, 4], 8) is None


def test_tsp_known_square():
    d = [[0, 1, 2, 1], [1, 0, 1, 2], [2, 1, 0, 1], [1, 2, 1, 0]]
    assert tsp_held_karp(d)[0] == 4 == tsp_brute_force(d)[0]
