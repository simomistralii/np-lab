"""Circuits: evaluation, Tseitin, and exact minimization cross-checked two ways."""
import pytest

from nplab import cdcl, check_sat, dpll
from nplab.research import circuits as C
from nplab.research.circuits import (
    Circuit,
    all_complexities,
    and_tt,
    find_circuit,
    input_tts,
    majority_tt,
    minimize,
    parity_tt,
    shannon_lower_bound,
    to_cnf,
    truth_table,
)


def test_apply_op_matches_tables():
    assert [C.apply_op(C.OPS["and"], a, b) for a in (0, 1) for b in (0, 1)] == [0, 0, 0, 1]
    assert [C.apply_op(C.OPS["xor"], a, b) for a in (0, 1) for b in (0, 1)] == [0, 1, 1, 0]
    assert [C.apply_op(C.OPS["nand"], a, b) for a in (0, 1) for b in (0, 1)] == [1, 1, 1, 0]


def test_circuit_evaluates_and_tabulates():
    c = Circuit(2)
    c.add("xor", 0, 1)
    assert [c.evaluate((a, b)) for a in (0, 1) for b in (0, 1)] == [0, 1, 1, 0]
    assert c.truth_table() == parity_tt(2) == 0b0110


def test_circuit_rejects_forward_references_and_bad_ops():
    with pytest.raises(ValueError):
        Circuit(2, [(C.OPS["and"], 0, 5)])
    with pytest.raises(ValueError):
        Circuit(2, [(99, 0, 1)])
    with pytest.raises(ValueError):
        Circuit(0)
    with pytest.raises(ValueError):
        Circuit(2).evaluate((1,))


def test_truth_tables_of_the_named_functions():
    assert parity_tt(3) == truth_table(lambda a, b, c: (a + b + c) % 2, 3)
    assert and_tt(2) == 0b1000
    assert majority_tt(3) == 0xE8
    assert input_tts(2) == [0b1010, 0b1100]


def test_tseitin_cnf_is_satisfiable_exactly_when_the_circuit_can_output_the_value():
    c = Circuit(2)
    c.add("and", 0, 1)
    sat_true, inputs = to_cnf(c, True)
    model = dpll(sat_true)
    assert model is not None
    assert [model[v] for v in inputs] == [True, True]
    assert check_sat(sat_true, model)
    # a circuit that always outputs 0 cannot be forced to 1
    always_zero = Circuit(2)
    always_zero.add(0, 0, 1)
    assert dpll(to_cnf(always_zero, True)[0]) is None
    assert dpll(to_cnf(always_zero, False)[0]) is not None


def test_tseitin_handles_a_gate_whose_inputs_are_the_same_node():
    c = Circuit(1)
    c.add("and", 0, 0)  # identity
    clauses, _ = to_cnf(c, True)
    model = cdcl(clauses)
    assert model is not None and model[1] is True


@pytest.mark.parametrize("n,max_size", [(2, 3), (3, 3)])
def test_sat_minimization_agrees_with_brute_force_search(n, max_size):
    """The SAT encoding and the breadth-first search are independent, so they
    cross-check each other on every function of n inputs."""
    bfs = all_complexities(n, max_size)
    for tt in range(1 << (1 << n)):
        expected = bfs.get(tt)
        result = minimize(tt, n, max_size)
        assert result.size == expected, f"truth table {tt:#x}"
        if result.circuit is not None:
            assert result.circuit.truth_table() == tt
            assert result.circuit.size == expected


def test_known_small_complexities():
    assert minimize(parity_tt(3), 3).size == 2
    assert minimize(and_tt(3), 3).size == 2
    assert minimize(majority_tt(3), 3).size == 4
    assert minimize(parity_tt(4), 4, 4).size == 3


def test_find_circuit_refuses_sizes_below_the_optimum():
    tt = majority_tt(3)
    assert find_circuit(tt, 3, 3) is None
    assert find_circuit(tt, 3, 4) is not None


def test_minimize_rejects_out_of_range_tables_and_tiny_n():
    with pytest.raises(ValueError):
        minimize(1 << 8, 3)
    with pytest.raises(ValueError):
        C.circuit_sat_encoding(0, 1, 1)
    with pytest.raises(ValueError):
        C.circuit_sat_encoding(0, 2, 0)


def test_zero_gate_circuits_are_the_projections():
    for i, tt in enumerate(input_tts(3)):
        result = minimize(tt, 3)
        assert result.size == 0
        assert result.circuit is not None
        assert result.circuit.out == i


def test_counting_bound_grows_and_stays_below_the_shannon_rate():
    bounds = [shannon_lower_bound(n) for n in range(2, 11)]
    assert bounds == sorted(bounds)
    for n, b in zip(range(2, 11), bounds):
        assert b <= 2 ** n / n  # the counting bound cannot exceed Shannon's rate
    assert shannon_lower_bound(10) >= 70  # some 10-input function needs 70+ gates
