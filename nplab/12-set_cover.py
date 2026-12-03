"""Set cover: given a universe U = {0..u-1} and subsets of it, pick the fewest
subsets whose union is U. Classic NP-hard problem (Karp's 21 problems).
Solvers take and return indices into the `subsets` list."""
from __future__ import annotations

from collections.abc import Sequence
from itertools import combinations
from math import log


def _validate(universe_size: int, subsets: Sequence[Sequence[int]]) -> None:
    if universe_size < 0:
        raise ValueError("universe size must be non-negative")
    for s in subsets:
        for x in s:
            if not (0 <= x < universe_size):
                raise ValueError(f"element {x} outside universe of size {universe_size}")


def is_set_cover(universe_size: int, subsets: Sequence[Sequence[int]], chosen: Sequence[int]) -> bool:
    """True if the chosen subset indices cover every element of the universe."""
    covered: set[int] = set()
    for i in chosen:
        covered.update(subsets[i])
    return covered == set(range(universe_size))


def set_cover_brute_force(universe_size: int, subsets: Sequence[Sequence[int]]) -> list[int] | None:
    """O(2^m) exact minimum set cover over m subsets. Returns chosen indices,
    or None when the universe cannot be covered."""
    _validate(universe_size, subsets)
    m = len(subsets)
    for r in range(m + 1):
        for idx in combinations(range(m), r):
            if is_set_cover(universe_size, subsets, idx):
                return list(idx)
    return None


def set_cover_greedy(universe_size: int, subsets: Sequence[Sequence[int]]) -> list[int] | None:
    """Greedy set cover: repeatedly take the subset covering the most still-
    uncovered elements. Classic ln(n)-approximation: if the optimum has k sets,
    greedy uses at most k * (ln(s_max) + 1), where s_max is the largest subset
    size. Returns None when the universe cannot be covered."""
    _validate(universe_size, subsets)
    sets = [set(s) for s in subsets]
    uncovered = set(range(universe_size))
    chosen: list[int] = []
    while uncovered:
        best_i, best_gain = -1, 0
        for i, s in enumerate(sets):
            gain = len(s & uncovered)
            if gain > best_gain:
                best_i, best_gain = i, gain
        if best_i < 0:
            return None
        chosen.append(best_i)
        uncovered -= sets[best_i]
    return chosen


def greedy_approx_bound(universe_size: int, subsets: Sequence[Sequence[int]]) -> float:
    """The proven greedy guarantee: greedy_cost <= optimum * (ln(s_max) + 1)."""
    _validate(universe_size, subsets)
    s_max = max((len(s) for s in subsets), default=1)
    return log(max(s_max, 1)) + 1
