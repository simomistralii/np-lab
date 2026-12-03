"""Set cover, independent set and Hamiltonian cycle."""
import random
from itertools import combinations

from nplab import (
    complement_edges,
    greedy_approx_bound,
    hamiltonian_cycle,
    is_hamiltonian_cycle,
    is_independent_set,
    is_set_cover,
    max_clique,
    max_independent_set,
    max_independent_set_brute_force,
    set_cover_brute_force,
    set_cover_greedy,
)


def rand_graph(n, p, rng):
    return [(u, v) for u, v in combinations(range(n), 2) if rng.random() < p]


# ---- set cover ----

def test_set_cover_exact_vs_greedy():
    rng = random.Random(7)
    for _ in range(200):
        u = rng.randint(1, 9)
        m = rng.randint(1, 8)
        subs = [sorted({rng.randrange(u) for _ in range(rng.randint(1, u))}) for _ in range(m)]
        exact = set_cover_brute_force(u, subs)
        greedy = set_cover_greedy(u, subs)
        assert (exact is None) == (greedy is None)
        if exact is not None:
            assert is_set_cover(u, subs, greedy)
            assert len(greedy) >= len(exact)
            # proven bound: greedy <= optimum * (ln(s_max) + 1)
            assert len(greedy) <= len(exact) * greedy_approx_bound(u, subs) + 1e-9


def test_set_cover_known():
    subs = [{0, 1, 2}, {2, 3}, {3, 4}, {0, 4}]
    assert len(set_cover_brute_force(5, subs)) == 2


# ---- independent set ----

def test_independent_set_agrees():
    rng = random.Random(11)
    for _ in range(150):
        n = rng.randint(0, 10)
        edges = rand_graph(n, rng.random(), rng)
        a, b = max_independent_set(n, edges), max_independent_set_brute_force(n, edges)
        assert len(a) == len(b)
        assert is_independent_set(edges, a)


def test_independent_set_is_complement_clique():
    rng = random.Random(13)
    for _ in range(50):
        n = rng.randint(0, 9)
        edges = rand_graph(n, 0.4, rng)
        assert len(max_independent_set(n, edges)) == len(max_clique(n, complement_edges(n, edges)))


# ---- hamiltonian cycle ----

def hamiltonian_brute_force(n, edges):
    from itertools import permutations
    es = {frozenset(e) for e in edges}
    if n == 0:
        return None
    if n == 1:
        return [0, 0]
    for p in permutations(range(1, n)):
        cyc = [0, *p, 0]
        if all(frozenset((u, v)) in es for u, v in zip(cyc, cyc[1:])):
            return cyc
    return None


def test_hamiltonian_agrees_with_brute_force():
    rng = random.Random(17)
    for _ in range(150):
        n = rng.randint(1, 8)
        edges = rand_graph(n, rng.random(), rng)
        fast, slow = hamiltonian_cycle(n, edges), hamiltonian_brute_force(n, edges)
        assert (fast is None) == (slow is None)
        if fast is not None:
            assert is_hamiltonian_cycle(n, edges, fast)


def test_hamiltonian_known():
    cycle4 = [(0, 1), (1, 2), (2, 3), (3, 0)]
    assert is_hamiltonian_cycle(4, cycle4, hamiltonian_cycle(4, cycle4))
    star = [(0, 1), (0, 2), (0, 3)]
    assert hamiltonian_cycle(4, star) is None
