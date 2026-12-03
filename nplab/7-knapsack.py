"""0/1 knapsack. Items are (weight, value) pairs with non-negative ints.
Exact solvers return (best_value, chosen_indices)."""
from __future__ import annotations

from collections.abc import Sequence
from itertools import combinations

Item = tuple[int, int]


def _validate(items: Sequence[Item], capacity: int) -> None:
    if capacity < 0:
        raise ValueError("capacity must be non-negative")
    for w, v in items:
        if w < 0 or v < 0:
            raise ValueError("item weights and values must be non-negative")


def knapsack_brute_force(items: Sequence[Item], capacity: int) -> tuple[int, list[int]]:
    """O(2^n) exact."""
    _validate(items, capacity)
    best: tuple[int, list[int]] = (0, [])
    for r in range(len(items) + 1):
        for idx in combinations(range(len(items)), r):
            w = sum(items[i][0] for i in idx)
            v = sum(items[i][1] for i in idx)
            if w <= capacity and v > best[0]:
                best = (v, list(idx))
    return best


def knapsack_dp(items: Sequence[Item], capacity: int) -> tuple[int, list[int]]:
    """Pseudo-polynomial O(n * capacity) exact: the running time depends on the
    *value* of the capacity, not the bit length of the input, so this does not
    place knapsack in P."""
    _validate(items, capacity)
    n = len(items)
    table = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i, (w, v) in enumerate(items, 1):
        for c in range(capacity + 1):
            table[i][c] = table[i - 1][c]
            if w <= c and table[i - 1][c - w] + v > table[i][c]:
                table[i][c] = table[i - 1][c - w] + v
    chosen, c = [], capacity
    for i in range(n, 0, -1):
        if table[i][c] != table[i - 1][c]:
            chosen.append(i - 1)
            c -= items[i - 1][0]
    return table[n][capacity], sorted(chosen)


def knapsack_greedy(items: Sequence[Item], capacity: int) -> tuple[int, list[int]]:
    """Heuristic: take items by value/weight ratio, then compare with the best single
    item. Gives at least half of the optimum (standard 1/2-approximation)."""
    _validate(items, capacity)
    order = sorted(range(len(items)),
                   key=lambda i: items[i][1] / items[i][0] if items[i][0] else float("inf"),
                   reverse=True)
    w = v = 0
    chosen = []
    for i in order:
        if w + items[i][0] <= capacity:
            w += items[i][0]
            v += items[i][1]
            chosen.append(i)
    singles = [i for i in range(len(items)) if items[i][0] <= capacity]
    if singles:
        top = max(singles, key=lambda i: items[i][1])
        if items[top][1] > v:
            return items[top][1], [top]
    return v, sorted(chosen)
