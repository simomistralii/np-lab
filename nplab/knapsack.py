"""0/1 knapsack. Items are (weight, value) pairs with non-negative ints.
Exact solvers return (best_value, chosen_indices)."""
from itertools import combinations


def knapsack_brute_force(items, capacity):
    """O(2^n) exact."""
    best = (0, [])
    for r in range(len(items) + 1):
        for idx in combinations(range(len(items)), r):
            w = sum(items[i][0] for i in idx)
            v = sum(items[i][1] for i in idx)
            if w <= capacity and v > best[0]:
                best = (v, list(idx))
    return best


def knapsack_dp(items, capacity):
    """Pseudo-polynomial O(n * capacity) exact."""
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


def knapsack_greedy(items, capacity):
    """Heuristic: take items by value/weight ratio, then compare with the best single
    item. Gives at least half of the optimum."""
    order = sorted(range(len(items)), key=lambda i: items[i][1] / items[i][0] if items[i][0] else float("inf"), reverse=True)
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
