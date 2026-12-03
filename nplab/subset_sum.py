"""Subset sum: find a subset of non-negative ints adding to target.
Each solver returns a list of chosen values, or None."""
from __future__ import annotations

from collections.abc import Sequence
from itertools import combinations


def _validate(nums: Sequence[int], target: int) -> None:
    if target < 0:
        raise ValueError("target must be non-negative")
    for x in nums:
        if not isinstance(x, int) or isinstance(x, bool) or x < 0:
            raise ValueError(f"invalid item {x!r}: numbers must be non-negative ints")


def subset_sum_brute_force(nums: Sequence[int], target: int) -> list[int] | None:
    """O(2^n)."""
    _validate(nums, target)
    for r in range(len(nums) + 1):
        for c in combinations(nums, r):
            if sum(c) == target:
                return list(c)
    return None


def subset_sum_dp(nums: Sequence[int], target: int) -> list[int] | None:
    """Pseudo-polynomial O(n * target): the running time depends on the *value*
    of the target, not the bit length of the input, so this does not place
    subset sum in P. Fast only while target stays small."""
    _validate(nums, target)
    reach: dict[int, list[int]] = {0: []}
    for x in nums:
        for s, chosen in list(reach.items()):
            t = s + x
            if t <= target and t not in reach:
                reach[t] = [*chosen, x]
    return reach.get(target)


def subset_sum_meet_in_middle(nums: Sequence[int], target: int) -> list[int] | None:
    """O(2^(n/2))."""
    _validate(nums, target)
    half = len(nums) // 2

    def sums(part: Sequence[int]) -> dict[int, list[int]]:
        out: dict[int, list[int]] = {0: []}
        for x in part:
            for s, c in list(out.items()):
                out.setdefault(s + x, [*c, x])
        return out

    left, right = sums(nums[:half]), sums(nums[half:])
    for s, c in left.items():
        if target - s in right:
            return c + right[target - s]
    return None


def is_valid_subset(nums: Sequence[int], chosen: Sequence[int], target: int) -> bool:
    """True if `chosen` is a sub-multiset of nums that sums to target."""
    pool = list(nums)
    for x in chosen:
        if x not in pool:
            return False
        pool.remove(x)
    return sum(chosen) == target


def subset_sum_count(nums: Sequence[int], target: int) -> int:
    """Number of index subsets that sum to target (non-negative ints), via DP.
    Pseudo-polynomial, same caveat as subset_sum_dp."""
    _validate(nums, target)
    ways = [0] * (target + 1)
    ways[0] = 1
    for x in nums:
        for s in range(target, x - 1, -1):
            ways[s] += ways[s - x]
    return ways[target]
