import pytest

from nplab import (
    brute_force_sat,
    chromatic_number,
    dpll,
    hamiltonian_cycle,
    is_independent_set,
    max_clique,
    max_independent_set,
    vertex_cover_brute_force,
)
from nplab.families import (
    complete_bipartite,
    complete_graph,
    cycle_graph,
    grid_graph,
    path_graph,
    petersen_graph,
    pigeonhole,
    planted_ksat,
    xor_chain,
)


@pytest.mark.parametrize("h", [1, 2, 3, 4])
def test_pigeonhole_unsat(h):
    assert dpll(pigeonhole(h)) is None
    if h <= 2:
        assert brute_force_sat(pigeonhole(h)) is None


def test_pigeonhole_size():
    f = pigeonhole(3)
    assert len(f) == 4 + 3 * 6


def test_xor_chain_status():
    assert dpll(xor_chain(5, satisfiable=False)) is None
    assert dpll(xor_chain(5, satisfiable=True)) is not None
    assert dpll(xor_chain(6, satisfiable=True)) is not None
    with pytest.raises(ValueError):
        xor_chain(6, satisfiable=False)
    with pytest.raises(ValueError):
        xor_chain(1)


def test_planted_satisfiable_and_validated():
    f, model = planted_ksat(20, 80, seed=1)
    assert all(any(model[abs(x)] == (x > 0) for x in c) for c in f)
    with pytest.raises(ValueError):
        planted_ksat(0, 1)


@pytest.mark.parametrize("n", [3, 4, 5, 8, 9])
def test_cycle(n):
    nv, e = cycle_graph(n)
    assert chromatic_number(nv, e) == (2 if n % 2 == 0 else 3)
    assert hamiltonian_cycle(nv, e) is not None
    assert len(max_independent_set(nv, e)) == n // 2


def test_cycle_validation():
    with pytest.raises(ValueError):
        cycle_graph(2)


@pytest.mark.parametrize("n", [1, 2, 4, 6])
def test_complete(n):
    nv, e = complete_graph(n)
    assert chromatic_number(nv, e) == n
    assert len(max_clique(nv, e)) == n
    assert len(max_independent_set(nv, e)) == 1


@pytest.mark.parametrize(("a", "b"), [(1, 1), (2, 3), (4, 4)])
def test_complete_bipartite(a, b):
    nv, e = complete_bipartite(a, b)
    assert chromatic_number(nv, e) == 2
    assert len(max_independent_set(nv, e)) == max(a, b)
    assert len(vertex_cover_brute_force(nv, e) or []) == min(a, b)


@pytest.mark.parametrize(("r", "c"), [(1, 5), (2, 3), (3, 3), (3, 4)])
def test_grid(r, c):
    nv, e = grid_graph(r, c)
    assert chromatic_number(nv, e) == 2
    ind = max_independent_set(nv, e)
    assert is_independent_set(e, ind)
    assert len(ind) == (r * c + 1) // 2


def test_path():
    nv, e = path_graph(7)
    assert len(max_independent_set(nv, e)) == 4
    assert chromatic_number(nv, e) == 2


def test_petersen():
    nv, e = petersen_graph()
    assert len(e) == 15
    assert chromatic_number(nv, e) == 3
    assert len(max_independent_set(nv, e)) == 4
    assert len(max_clique(nv, e)) == 2
    assert hamiltonian_cycle(nv, e) is None
