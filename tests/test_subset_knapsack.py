import random

import pytest

from nplab import (subset_sum_brute_force, subset_sum_dp, subset_sum_meet_in_middle,
                   subset_sum_count, is_valid_subset, knapsack_brute_force, knapsack_dp,
                   knapsack_greedy)


@pytest.mark.parametrize("seed", range(30))
def test_subset_sum_solutions_are_valid_and_agree(seed):
    rng = random.Random(seed)
    nums = [rng.randint(0, 25) for _ in range(rng.randint(0, 13))]
    target = rng.randint(0, 80)
    results = [f(nums, target) for f in (subset_sum_brute_force, subset_sum_dp, subset_sum_meet_in_middle)]
    assert len({r is None for r in results}) == 1
    for r in results:
        if r is not None:
            assert is_valid_subset(nums, r, target)
    assert (subset_sum_count(nums, target) > 0) == (results[0] is not None)


@pytest.mark.parametrize("seed", range(20))
def test_subset_sum_count_matches_enumeration(seed):
    rng = random.Random(seed)
    nums = [rng.randint(0, 9) for _ in range(rng.randint(0, 10))]
    target = rng.randint(0, 30)
    n = len(nums)
    brute = sum(1 for m in range(1 << n) if sum(nums[i] for i in range(n) if m >> i & 1) == target)
    assert subset_sum_count(nums, target) == brute


def test_subset_sum_known_values():
    assert subset_sum_count([1, 1, 1], 2) == 3
    assert subset_sum_count([], 0) == 1
    assert subset_sum_count([5], 0) == 1
    assert is_valid_subset([1, 2, 2], [2, 2], 4)
    assert not is_valid_subset([1, 2], [2, 2], 4)
    assert not is_valid_subset([1, 2], [1], 2)


def test_meet_in_middle_handles_zero_and_duplicates():
    assert subset_sum_meet_in_middle([0, 0, 4, 4], 8) is not None
    assert subset_sum_meet_in_middle([7, 7, 7], 14) is not None
    assert subset_sum_meet_in_middle([7, 7, 7], 15) is None


def rand_items(rng, n):
    return [(rng.randint(1, 12), rng.randint(1, 30)) for _ in range(n)]


@pytest.mark.parametrize("seed", range(30))
def test_knapsack_exact_solvers_agree(seed):
    rng = random.Random(seed)
    items = rand_items(rng, rng.randint(0, 11))
    cap = rng.randint(0, 40)
    vb, ib = knapsack_brute_force(items, cap)
    vd, idp = knapsack_dp(items, cap)
    assert vb == vd
    for v, idx in ((vb, ib), (vd, idp)):
        assert sum(items[i][0] for i in idx) <= cap
        assert sum(items[i][1] for i in idx) == v


@pytest.mark.parametrize("seed", range(30))
def test_knapsack_greedy_is_feasible_and_half_optimal(seed):
    rng = random.Random(seed)
    items = rand_items(rng, rng.randint(1, 11))
    cap = rng.randint(1, 40)
    opt = knapsack_dp(items, cap)[0]
    v, idx = knapsack_greedy(items, cap)
    assert sum(items[i][0] for i in idx) <= cap
    assert sum(items[i][1] for i in idx) == v
    assert 2 * v >= opt


def test_knapsack_edge_cases():
    assert knapsack_dp([], 10) == (0, [])
    assert knapsack_brute_force([(5, 9)], 4) == (0, [])
    assert knapsack_greedy([(5, 9)], 4) == (0, [])
    assert knapsack_dp([(3, 5)], 3) == (5, [0])
