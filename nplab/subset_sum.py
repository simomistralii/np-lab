"""Subset sum: find a subset of non-negative ints adding to target.
Each solver returns a list of chosen values, or None."""
from itertools import combinations


def subset_sum_brute_force(nums, target):
    """O(2^n)."""
    for r in range(len(nums) + 1):
        for c in combinations(nums, r):
            if sum(c) == target:
                return list(c)
    return None


def subset_sum_dp(nums, target):
    """Pseudo-polynomial O(n * target). Fast only while target stays small."""
    reach = {0: []}
    for x in nums:
        for s, chosen in list(reach.items()):
            t = s + x
            if t <= target and t not in reach:
                reach[t] = chosen + [x]
    return reach.get(target)


def subset_sum_meet_in_middle(nums, target):
    """O(2^(n/2))."""
    half = len(nums) // 2
    def sums(part):
        out = {0: []}
        for x in part:
            for s, c in list(out.items()):
                out.setdefault(s + x, c + [x])
        return out
    left, right = sums(nums[:half]), sums(nums[half:])
    for s, c in left.items():
        if target - s in right:
            return c + right[target - s]
    return None
