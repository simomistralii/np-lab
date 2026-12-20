"""Resolution: the checker rejects bad proofs, and the searches find real ones."""
import pytest

from nplab.families import pigeonhole, xor_chain
from nplab.research.hard import ordering_principle, tseitin_random
from nplab.research.proof_complexity import (
    check_refutation,
    min_refutation_width,
    proof_width,
    refute_bounded_width,
    resolve_pairs,
    treelike_refutation,
)

CONTRADICTION = [[1], [-1]]
SQUARE = [[1, 2], [-1, 2], [1, -2], [-1, -2]]


def test_a_two_step_refutation_checks_out():
    proof = [("axiom", 0), ("axiom", 1), ("resolve", 0, 1, 1)]
    derived = check_refutation(CONTRADICTION, proof)
    assert derived[-1] == frozenset()
    assert proof_width(CONTRADICTION, proof) == 0


@pytest.mark.parametrize("proof,message", [
    ([("axiom", 0)], "does not end with the empty clause"),
    ([("axiom", 9)], "bad axiom reference"),
    ([()], "empty step"),
    ([("axiom", 0), ("axiom", 1), ("resolve", 0, 1)], "resolve needs"),
    ([("axiom", 0), ("axiom", 1), ("resolve", 0, 5, 1)], "earlier steps"),
    ([("axiom", 0), ("axiom", 1), ("resolve", 0, 1, -1)], "positive variable"),
    ([("axiom", 0), ("axiom", 0), ("resolve", 0, 1, 1)], "must contain"),
    ([("fly", 0)], "unknown rule"),
])
def test_the_checker_names_the_first_wrong_step(proof, message):
    with pytest.raises(ValueError, match=message):
        check_refutation(CONTRADICTION, proof)


def test_width_bounded_search_finds_a_checked_refutation():
    proof = refute_bounded_width(SQUARE, 1)
    assert proof is not None
    check_refutation(SQUARE, proof)
    assert proof_width(SQUARE, proof) <= 1
    assert min_refutation_width(SQUARE) == 1  # the intermediate clauses [2] and [-2]


def test_width_bounded_search_returns_none_for_a_satisfiable_formula():
    assert refute_bounded_width([[1, 2], [-1, 2]], 3) is None
    assert min_refutation_width([[1, 2], [-1, 2]], 3) is None


def test_the_empty_clause_in_the_input_is_its_own_refutation():
    proof = refute_bounded_width([[]], 0)
    assert proof == [("axiom", 0)]


def test_tautologies_in_the_input_are_skipped():
    proof = refute_bounded_width([[1, -1], [2], [-2]], 1)
    assert proof is not None
    check_refutation([[1, -1], [2], [-2]], proof)


def test_pigeonhole_width_grows_with_the_number_of_holes():
    assert [min_refutation_width(pigeonhole(h), 6) for h in (1, 2, 3)] == [1, 2, 3]


def test_treelike_refutation_is_checked_and_grows_on_pigeonhole():
    sizes = []
    for holes in (2, 3, 4, 5):
        result = treelike_refutation(pigeonhole(holes))
        assert result is not None
        check_refutation(pigeonhole(holes), result.proof)
        sizes.append(result.size)
    assert sizes == sorted(sizes)
    assert sizes[-1] > 4 * sizes[0]  # the growth is not linear


def test_treelike_refutation_says_none_when_the_formula_is_satisfiable():
    assert treelike_refutation([[1, 2], [-1, 2]]) is None
    assert treelike_refutation(xor_chain(4)) is None


def test_treelike_refutation_handles_unit_contradictions():
    result = treelike_refutation(CONTRADICTION)
    assert result is not None and result.leaves == 2
    check_refutation(CONTRADICTION, result.proof)


@pytest.mark.parametrize("formula", [
    pigeonhole(3),
    ordering_principle(4),
    tseitin_random(8, 0),
    xor_chain(5, satisfiable=False),
])
def test_unsatisfiable_families_all_get_a_checked_tree_refutation(formula):
    result = treelike_refutation(formula)
    assert result is not None
    check_refutation(formula, result.proof)
    assert result.size <= len(result.proof)


def test_searches_give_up_loudly_rather_than_hanging():
    big = tseitin_random(14, 0)
    with pytest.raises(RuntimeError):
        refute_bounded_width(big, 6, max_clauses=500, max_resolutions=10_000)
    with pytest.raises(RuntimeError):
        treelike_refutation(big, max_leaves=5)


def test_resolve_pairs_counts_clashing_pairs():
    assert resolve_pairs(CONTRADICTION) == 1
    assert resolve_pairs([[1], [2]]) == 0
    assert resolve_pairs(SQUARE) == 6  # every pair of the four clashes
