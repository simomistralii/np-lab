"""Travelling salesman on a symmetric or asymmetric distance matrix.
Each function returns (cost, tour) where tour starts and ends at city 0."""
from __future__ import annotations

import math
import random
from collections.abc import Sequence
from itertools import permutations

Matrix = Sequence[Sequence[float]]
Tour = list[int]


def _validate_matrix(d: Matrix) -> int:
    n = len(d)
    if n == 0:
        raise ValueError("distance matrix must have at least one city")
    for row in d:
        if len(row) != n:
            raise ValueError("distance matrix must be square")
    return n


def _cost(d: Matrix, tour: Sequence[int]) -> float:
    return sum(d[a][b] for a, b in zip(tour, tour[1:]))


def tsp_brute_force(d: Matrix) -> tuple[float, Tour]:
    """O(n!) exact."""
    n = _validate_matrix(d)
    if n == 1:
        return 0, [0, 0]
    best: tuple[float, Tour] | None = None
    for p in permutations(range(1, n)):
        t = [0, *p, 0]
        c = _cost(d, t)
        if best is None or c < best[0]:
            best = (c, t)
    assert best is not None  # n >= 2 guarantees at least one permutation
    return best


def tsp_held_karp(d: Matrix) -> tuple[float, Tour]:
    """O(n^2 2^n) exact dynamic programming."""
    n = _validate_matrix(d)
    if n == 1:
        return 0, [0, 0]
    INF = float("inf")
    dp = {(1 << i, i): (d[0][i], 0) for i in range(1, n)}
    for _size in range(2, n):
        nxt: dict[tuple[int, int], tuple[float, int]] = {}
        for (mask, j), (c, _) in dp.items():
            for k in range(1, n):
                if mask & (1 << k):
                    continue
                m2 = mask | (1 << k)
                nc = c + d[j][k]
                if nc < nxt.get((m2, k), (INF,))[0]:
                    nxt[(m2, k)] = (nc, j)
        dp = {**dp, **nxt}
    full = (1 << n) - 2
    cost, last = min((dp[(full, j)][0] + d[j][0], j) for j in range(1, n))
    tour, mask = [0], full
    while last:
        tour.append(last)
        prev = dp[(mask, last)][1]
        mask ^= 1 << last
        last = prev
    tour.append(0)
    tour = tour[:1] + tour[1:-1][::-1] + tour[-1:]
    return cost, tour


def tsp_nearest_neighbor(d: Matrix) -> tuple[float, Tour]:
    """O(n^2) heuristic. Fast, not optimal."""
    n = _validate_matrix(d)
    tour, seen = [0], {0}
    while len(tour) < n:
        j = min((k for k in range(n) if k not in seen), key=lambda k: d[tour[-1]][k])
        tour.append(j)
        seen.add(j)
    tour.append(0)
    return _cost(d, tour), tour


def tour_cost(d: Matrix, tour: Sequence[int]) -> float:
    """Cost of a closed tour (list that starts and ends at the same city)."""
    return _cost(d, tour)


def is_valid_tour(d: Matrix, tour: Sequence[int]) -> bool:
    """True if tour visits every city exactly once and returns to its start."""
    n = len(d)
    return len(tour) == n + 1 and tour[0] == tour[-1] and sorted(tour[:-1]) == list(range(n))


def tsp_two_opt(d: Matrix, tour: Sequence[int] | None = None) -> tuple[float, Tour]:
    """2-opt local search, starting from nearest neighbor by default. Heuristic:
    never worse than its starting tour, not guaranteed optimal."""
    n = _validate_matrix(d)
    if n <= 3:
        return tsp_brute_force(d)
    best = list(tour) if tour else tsp_nearest_neighbor(d)[1]
    best_cost = _cost(d, best)
    improved = True
    while improved:
        improved = False
        for i in range(1, n - 1):
            for j in range(i + 1, n):
                cand = best[:i] + best[i:j + 1][::-1] + best[j + 1:]
                c = _cost(d, cand)
                if c < best_cost:
                    best, best_cost, improved = cand, c, True
    return best_cost, best


def mst_lower_bound(d: Matrix) -> float:
    """Weight of a minimum spanning tree (Prim). For a symmetric matrix with
    non-negative weights this is a lower bound on the optimal tour cost."""
    n = _validate_matrix(d)
    if n <= 1:
        return 0
    in_tree, dist = {0}, {j: d[0][j] for j in range(1, n)}
    total: float = 0
    while dist:
        j = min(dist, key=lambda k: dist[k])
        total += dist.pop(j)
        in_tree.add(j)
        dist = {k: min(v, d[j][k]) for k, v in dist.items()}
    return total


def random_euclidean(n: int, seed: int = 0, size: int = 100) -> list[list[int]]:
    """Random symmetric distance matrix from n points in a size x size square (ints, rounded)."""
    if n < 1:
        raise ValueError("need at least one city")
    rng = random.Random(seed)
    pts = [(rng.uniform(0, size), rng.uniform(0, size)) for _ in range(n)]
    return [[round(math.dist(p, q)) for q in pts] for p in pts]
