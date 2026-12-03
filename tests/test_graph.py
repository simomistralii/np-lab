import random
from itertools import combinations

import pytest

from nplab import (vertex_cover_brute_force, vertex_cover_2approx, is_vertex_cover,
                   graph_coloring, chromatic_number, is_proper_coloring, max_clique,
                   max_clique_brute_force)


def rand_graph(seed, n_max=9, p=0.4):
    rng = random.Random(seed)
    n = rng.randint(1, n_max)
    return n, [e for e in combinations(range(n), 2) if rng.random() < p]


@pytest.mark.parametrize("seed", range(30))
def test_vertex_cover_exact_and_2approx(seed):
    n, edges = rand_graph(seed)
    opt = vertex_cover_brute_force(n, edges)
    approx = vertex_cover_2approx(n, edges)
    assert is_vertex_cover(edges, opt)
    assert is_vertex_cover(edges, approx)
    assert len(approx) <= 2 * len(opt)
    assert len(approx) >= len(opt)


@pytest.mark.parametrize("seed", range(30))
def test_max_clique_matches_brute_force(seed):
    n, edges = rand_graph(seed, p=0.55)
    fast, slow = max_clique(n, edges), max_clique_brute_force(n, edges)
    assert len(fast) == len(slow)
    es = {frozenset(e) for e in edges}
    assert all(frozenset(p) in es for p in combinations(fast, 2))


@pytest.mark.parametrize("seed", range(20))
def test_coloring_is_proper_and_chromatic_number_is_tight(seed):
    n, edges = rand_graph(seed, n_max=8)
    k = chromatic_number(n, edges)
    colors = graph_coloring(n, edges, k)
    assert colors is not None and is_proper_coloring(edges, colors)
    assert max(colors) < k
    if k > 1:
        assert graph_coloring(n, edges, k - 1) is None


def test_known_graphs():
    triangle = (3, [(0, 1), (1, 2), (0, 2)])
    assert chromatic_number(*triangle) == 3
    assert max_clique(*triangle) == [0, 1, 2]
    odd_cycle = (5, [(i, (i + 1) % 5) for i in range(5)])
    assert chromatic_number(*odd_cycle) == 3
    assert len(vertex_cover_brute_force(*odd_cycle)) == 3
    k4 = (4, list(combinations(range(4), 2)))
    assert graph_coloring(*k4, 3) is None
    assert chromatic_number(5, []) == 1


def test_empty_graphs():
    assert vertex_cover_brute_force(3, []) == []
    assert vertex_cover_2approx(3, []) == []
    assert len(max_clique(3, [])) == 1
