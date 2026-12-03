"""Travelling salesman on a symmetric or asymmetric distance matrix.
Each function returns (cost, tour) where tour starts and ends at city 0."""
from itertools import permutations


def _cost(d, tour):
    return sum(d[a][b] for a, b in zip(tour, tour[1:]))


def tsp_brute_force(d):
    """O(n!) exact."""
    n = len(d)
    if n == 1:
        return 0, [0, 0]
    best = None
    for p in permutations(range(1, n)):
        t = [0, *p, 0]
        c = _cost(d, t)
        if best is None or c < best[0]:
            best = (c, t)
    return best


def tsp_held_karp(d):
    """O(n^2 2^n) exact dynamic programming."""
    n = len(d)
    if n == 1:
        return 0, [0, 0]
    INF = float("inf")
    dp = {(1 << i, i): (d[0][i], 0) for i in range(1, n)}
    for size in range(2, n):
        nxt = {}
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


def tsp_nearest_neighbor(d):
    """O(n^2) heuristic. Fast, not optimal."""
    n = len(d)
    tour, seen = [0], {0}
    while len(tour) < n:
        j = min((k for k in range(n) if k not in seen), key=lambda k: d[tour[-1]][k])
        tour.append(j)
        seen.add(j)
    tour.append(0)
    return _cost(d, tour), tour
