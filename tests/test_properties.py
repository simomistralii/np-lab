"""Property-based tests with Hypothesis: the invariants every solver must keep,
checked on generated instances instead of hand-picked ones."""
from itertools import product

from hypothesis import given, settings
from hypothesis import strategies as st

from nplab import (
    brute_force_sat,
    check_sat,
    chromatic_number,
    count_models,
    dpll,
    dpll_basic,
    graph_coloring,
    is_independent_set,
    is_proper_coloring,
    is_set_cover,
    is_valid_subset,
    is_valid_tour,
    is_vertex_cover,
    knapsack_brute_force,
    knapsack_dp,
    knapsack_greedy,
    max_clique,
    max_clique_brute_force,
    max_independent_set,
    mst_lower_bound,
    set_cover_brute_force,
    set_cover_greedy,
    subset_sum_brute_force,
    subset_sum_count,
    subset_sum_dp,
    subset_sum_meet_in_middle,
    tour_cost,
    tsp_brute_force,
    tsp_held_karp,
    tsp_nearest_neighbor,
    tsp_two_opt,
    vertex_cover_2approx,
    vertex_cover_brute_force,
)


@st.composite
def cnf(draw, max_vars=8, max_clauses=20, max_len=3):
    n = draw(st.integers(1, max_vars))
    m = draw(st.integers(0, max_clauses))
    return [[draw(st.integers(1, n)) * draw(st.sampled_from((-1, 1)))
             for _ in range(draw(st.integers(1, max_len)))] for _ in range(m)]


@st.composite
def matrix(draw, max_n=7):
    n = draw(st.integers(1, max_n))
    return [[0 if i == j else draw(st.integers(0, 60)) for j in range(n)] for i in range(n)]


@st.composite
def sym_matrix(draw, max_n=7):
    n = draw(st.integers(1, max_n))
    d = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            d[i][j] = d[j][i] = draw(st.integers(0, 60))
    return d


@st.composite
def graph(draw, max_n=10):
    n = draw(st.integers(0, max_n))
    edges = [(u, v) for u in range(n) for v in range(u + 1, n) if draw(st.booleans())]
    return n, edges


@st.composite
def knapsack_instance(draw, max_items=10):
    items = [(draw(st.integers(0, 15)), draw(st.integers(0, 20)))
             for _ in range(draw(st.integers(0, max_items)))]
    cap = draw(st.integers(0, 40))
    return items, cap


@st.composite
def subset_sum_instance(draw, max_len=12):
    nums = [draw(st.integers(0, 25)) for _ in range(draw(st.integers(0, max_len)))]
    return nums, draw(st.integers(0, 60))


@st.composite
def cover_instance(draw, max_u=9, max_sets=7):
    u = draw(st.integers(1, max_u))
    m = draw(st.integers(1, max_sets))
    subs = [sorted({draw(st.integers(0, u - 1)) for _ in range(draw(st.integers(1, 4)))})
            for _ in range(m)]
    return u, subs


FAST = settings(max_examples=60, deadline=None)


# ---- SAT ----

@FAST
@given(cnf())
def test_dpll_matches_brute_force(f):
    b, d, s = brute_force_sat(f), dpll(f), dpll_basic(f)
    assert (b is None) == (d is None) == (s is None)
    if d is not None:
        assert check_sat(f, d) and check_sat(f, s)


@FAST
@given(cnf(max_vars=6, max_clauses=10))
def test_count_models_matches_brute_force(f):
    n = max((abs(lit) for c in f for lit in c), default=0)
    expect = sum(1 for bits in product([False, True], repeat=n)
                 if check_sat(f, {i + 1: b for i, b in enumerate(bits)}))
    assert count_models(f) == expect


# ---- TSP ----

@FAST
@given(matrix())
def test_held_karp_matches_brute_force(d):
    cb, _ = tsp_brute_force(d)
    ch, th = tsp_held_karp(d)
    assert cb == ch
    assert is_valid_tour(d, th)
    assert tour_cost(d, th) == ch


@FAST
@given(matrix())
def test_heuristics_never_beat_optimum(d):
    opt = tsp_brute_force(d)[0]
    assert tsp_nearest_neighbor(d)[0] >= opt
    cost, tour = tsp_two_opt(d)
    assert opt <= cost
    assert is_valid_tour(d, tour)


@FAST
@given(sym_matrix())
def test_mst_lower_bound(d):
    assert mst_lower_bound(d) <= tsp_held_karp(d)[0]


# ---- subset sum ----

@FAST
@given(subset_sum_instance())
def test_subset_sum_solvers_agree(inst):
    nums, t = inst
    res = [f(nums, t) for f in (subset_sum_brute_force, subset_sum_dp,
                                subset_sum_meet_in_middle)]
    assert len({r is None for r in res}) == 1
    for r in res:
        if r is not None:
            assert is_valid_subset(nums, r, t)


@FAST
@given(subset_sum_instance(max_len=9))
def test_subset_sum_count(inst):
    nums, t = inst
    from itertools import combinations
    expect = sum(1 for r in range(len(nums) + 1)
                 for c in combinations(range(len(nums)), r)
                 if sum(nums[i] for i in c) == t)
    assert subset_sum_count(nums, t) == expect


# ---- knapsack ----

@FAST
@given(knapsack_instance())
def test_knapsack_exact_agree_and_greedy_bound(inst):
    items, cap = inst
    vb, ib = knapsack_brute_force(items, cap)
    vd, idp = knapsack_dp(items, cap)
    assert vb == vd and ib == idp
    vg, ig = knapsack_greedy(items, cap)
    assert vg * 2 >= vb  # proven 1/2-approximation
    assert sum(items[i][0] for i in ig) <= cap


# ---- graphs ----

@FAST
@given(graph())
def test_vertex_cover_2approx(g):
    n, edges = g
    opt = vertex_cover_brute_force(n, edges)
    approx = vertex_cover_2approx(n, edges)
    assert is_vertex_cover(edges, approx)
    assert len(approx) <= 2 * len(opt)


@FAST
@given(graph(max_n=9))
def test_max_clique_agrees(g):
    n, edges = g
    a = max_clique(n, edges)
    assert len(a) == len(max_clique_brute_force(n, edges))


@FAST
@given(graph(max_n=8))
def test_coloring_and_chromatic_number(g):
    n, edges = g
    chi = chromatic_number(n, edges)
    if n == 0:
        assert chi == 0
        return
    coloring = graph_coloring(n, edges, chi)
    assert coloring is not None and is_proper_coloring(edges, coloring)
    assert graph_coloring(n, edges, chi - 1) is None


@FAST
@given(graph(max_n=9))
def test_independent_set_size_with_clique(g):
    n, edges = g
    a = max_independent_set(n, edges)
    assert is_independent_set(edges, a)
    vc = vertex_cover_brute_force(n, edges)
    assert len(a) + len(vc) == n


# ---- set cover ----

@FAST
@given(cover_instance())
def test_set_cover_greedy_valid(inst):
    u, subs = inst
    exact = set_cover_brute_force(u, subs)
    greedy = set_cover_greedy(u, subs)
    assert (exact is None) == (greedy is None)
    if greedy is not None:
        assert is_set_cover(u, subs, greedy)
        assert len(greedy) >= len(exact)
