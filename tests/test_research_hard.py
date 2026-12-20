"""Hard families: the known answers are actually right, and the generators are deterministic."""
import pytest

from nplab import cdcl, check_sat
from nplab.research.hard import (
    FAMILIES,
    factoring_cnf,
    generate,
    is_probable_prime,
    multiplier_circuit,
    ordering_principle,
    random_regular_graph,
    random_semiprime,
    tseitin,
    tseitin_random,
)


@pytest.mark.parametrize("family", sorted(FAMILIES))
def test_every_family_generates_and_is_deterministic(family):
    first = generate(family, FAMILIES[family].sizes[0], 3)
    again = generate(family, FAMILIES[family].sizes[0], 3)
    assert first.clauses == again.clauses
    assert first.family == family
    assert first.n_vars >= 1
    assert first.note


@pytest.mark.parametrize("family", sorted(FAMILIES))
def test_known_answers_hold_at_the_small_sizes(family):
    """Where a family claims to know its answer, a complete solver has to agree."""
    for size in FAMILIES[family].sizes[:3]:
        for seed in (0, 1):
            instance = generate(family, size, seed)
            if instance.expected is None:
                continue
            model = cdcl(instance.clauses)
            assert (model is not None) is instance.expected, f"{family} {size} {seed}"
            if model is not None:
                assert check_sat(instance.clauses, model)


def test_unknown_families_are_marked_unknown():
    assert generate("random-3sat", 20, 0).expected is None
    assert generate("random-2sat", 20, 0).expected is None


def test_generate_rejects_an_unknown_family():
    with pytest.raises(ValueError, match="unknown family"):
        generate("no-such-family", 4)


def test_tseitin_parity_is_satisfiable_exactly_when_the_charge_is_even():
    edges = [(0, 1), (1, 2), (0, 2)]
    assert cdcl(tseitin(3, edges, [1, 0, 0])) is None
    assert cdcl(tseitin(3, edges, [1, 1, 0])) is not None
    assert cdcl(tseitin_random(8, 0, satisfiable=True)) is not None
    assert cdcl(tseitin_random(8, 0, satisfiable=False)) is None
    with pytest.raises(ValueError):
        tseitin(3, edges, [1, 0])


def test_random_regular_graph_is_simple_regular_and_connected():
    edges = random_regular_graph(10, 3, seed=1)
    assert len(edges) == 15
    assert len(set(edges)) == 15
    degree = {v: 0 for v in range(10)}
    for u, v in edges:
        assert u < v
        degree[u] += 1
        degree[v] += 1
    assert set(degree.values()) == {3}
    with pytest.raises(ValueError):
        random_regular_graph(3, 3)
    with pytest.raises(ValueError):
        random_regular_graph(5, 3)


def test_ordering_principle_is_unsatisfiable_and_rejects_bad_sizes():
    for n in (1, 2, 3, 4):
        assert cdcl(ordering_principle(n)) is None
    with pytest.raises(ValueError):
        ordering_principle(0)


def test_multiplier_circuit_multiplies():
    circ, p, q, prod = multiplier_circuit(3, 3)
    for a in range(8):
        for b in range(8):
            bits = [(a >> i) & 1 for i in range(3)] + [(b >> i) & 1 for i in range(3)]
            vals = list(bits)
            for op, x, y in circ.gates:
                vals.append((op >> (vals[x] + 2 * vals[y])) & 1)
            got = sum(vals[node] << i for i, node in enumerate(prod))
            assert got == a * b, (a, b, got)
    assert len(p) == len(q) == 3


def test_factoring_cnf_finds_a_real_factorisation():
    n = random_semiprime(4, seed=2)
    clauses, p_vars, q_vars = factoring_cnf(n)
    model = cdcl(clauses)
    assert model is not None
    p = sum(model[v] << i for i, v in enumerate(p_vars))
    q = sum(model[v] << i for i, v in enumerate(q_vars))
    assert p * q == n
    assert p > 1 and q > 1


def test_factoring_cnf_is_unsatisfiable_for_a_prime():
    assert cdcl(factoring_cnf(97)[0]) is None
    with pytest.raises(ValueError):
        factoring_cnf(1)
    with pytest.raises(ValueError):
        factoring_cnf(97, bits=2)


def test_primality_helper_agrees_with_trial_division():
    for n in range(2, 300):
        trial = all(n % d for d in range(2, int(n ** 0.5) + 1))
        assert is_probable_prime(n) is trial, n
    assert not is_probable_prime(1)
    assert is_probable_prime(2 ** 31 - 1)
    with pytest.raises(ValueError):
        random_semiprime(1)


def test_factoring_alternates_between_composite_and_prime_targets():
    assert generate("factoring", 3, 0).expected is True
    assert generate("factoring", 3, 1).expected is False
