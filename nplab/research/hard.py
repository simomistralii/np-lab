"""Hard instance families for stress-testing a claimed fast algorithm.

Every family below is chosen because something is *known* about it: either the
answer is known by construction (so a wrong answer is caught without solving
anything), or the family is a standard hard case for a whole class of
algorithms. A candidate polynomial-time SAT algorithm has to get all of them
right at every size, and its running time has to stay polynomial as the size
grows. :mod:`nplab.research.attack` runs exactly that experiment.

==================  ==========  ================================================
family              answer      why it is here
==================  ==========  ================================================
random-3sat         unknown     random 3-SAT at the threshold ratio 4.26; hard for
                                every known algorithm, exponential for resolution
                                (Chvatal and Szemeredi 1988)
planted-3sat        SAT         satisfiable by construction near the threshold;
                                catches algorithms that answer "UNSAT" too readily
pigeonhole          UNSAT       n+1 pigeons in n holes; exponential for resolution
                                (Haken 1985), so for DPLL and CDCL
tseitin             UNSAT       parity constraints on a random 3-regular graph
                                with odd total charge; exponential for resolution
                                (Urquhart 1987), easy for Gaussian elimination
ordering            UNSAT       every finite total order has a least element;
                                polynomial resolution proofs but large width
factoring           SAT/UNSAT   multiplier circuit for p * q = N; SAT iff N has a
                                non-trivial factorisation, so the answer is known
                                independently and a wrong one is caught at once
random-2sat         unknown     a control: 2-SAT is in P, so a good algorithm
                                should scale polynomially here
==================  ==========  ================================================
"""
from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass
from itertools import combinations, product

from ..families import pigeonhole, planted_ksat
from ..sat import Clauses, random_ksat
from .circuits import Circuit, to_cnf

THRESHOLD_3SAT = 4.26


@dataclass
class Instance:
    """One generated instance: ``expected`` is True (SAT), False (UNSAT) or None (unknown)."""

    family: str
    size: int
    seed: int
    clauses: Clauses
    expected: bool | None
    note: str = ""

    @property
    def n_vars(self) -> int:
        return max((abs(x) for c in self.clauses for x in c), default=0)


# --------------------------------------------------------------------------
# Generators
# --------------------------------------------------------------------------

def random_3sat_threshold(n: int, seed: int = 0, ratio: float = THRESHOLD_3SAT) -> Clauses:
    """Uniform random 3-SAT with round(ratio * n) clauses."""
    return random_ksat(n, max(1, round(ratio * n)), 3, seed)


def random_regular_graph(n: int, d: int = 3, seed: int = 0, max_tries: int = 1000) -> list[tuple[int, int]]:
    """A uniform-ish random connected d-regular simple graph on n vertices, by
    the configuration model with rejection. n * d must be even and n > d."""
    if n <= d or (n * d) % 2:
        raise ValueError("need n > d and n * d even")
    rng = random.Random(seed)
    for _ in range(max_tries):
        stubs = [v for v in range(n) for _ in range(d)]
        rng.shuffle(stubs)
        edges = set()
        ok = True
        for i in range(0, len(stubs), 2):
            u, v = stubs[i], stubs[i + 1]
            if u == v or (min(u, v), max(u, v)) in edges:
                ok = False
                break
            edges.add((min(u, v), max(u, v)))
        if ok and _connected(n, edges):
            return sorted(edges)
    raise RuntimeError("could not sample a simple connected regular graph")


def _connected(n: int, edges) -> bool:
    adj: dict[int, list[int]] = {v: [] for v in range(n)}
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    seen = {0}
    stack = [0]
    while stack:
        u = stack.pop()
        for w in adj[u]:
            if w not in seen:
                seen.add(w)
                stack.append(w)
    return len(seen) == n


def tseitin(n: int, edges: list[tuple[int, int]], charges: list[int]) -> Clauses:
    """Tseitin formula: one variable per edge (edge i is variable i+1), and for
    each vertex v the XOR of its edge variables equals charges[v]. On a
    connected graph it is satisfiable iff the sum of the charges is even."""
    if len(charges) != n:
        raise ValueError("one charge per vertex")
    incident: dict[int, list[int]] = {v: [] for v in range(n)}
    for i, (u, v) in enumerate(edges):
        incident[u].append(i + 1)
        incident[v].append(i + 1)
    clauses: Clauses = []
    for v in range(n):
        vars_ = incident[v]
        if not vars_:
            if charges[v] % 2:
                clauses.append([])  # an isolated vertex with odd charge: trivially UNSAT
            continue
        # forbid every assignment with the wrong parity
        for bits in product((0, 1), repeat=len(vars_)):
            if sum(bits) % 2 != charges[v] % 2:
                clauses.append([-x if b else x for x, b in zip(vars_, bits)])
    return clauses


def tseitin_random(n: int, seed: int = 0, satisfiable: bool = False, d: int = 3) -> Clauses:
    """Tseitin formula on a random connected d-regular graph (n even for d = 3).
    Charge 1 on vertex 0 only (UNSAT), or also on vertex 1 (SAT)."""
    edges = random_regular_graph(n, d, seed)
    charges = [0] * n
    charges[0] = 1
    if satisfiable:
        charges[1] = 1
    return tseitin(n, edges, charges)


def ordering_principle(n: int) -> Clauses:
    """GT_n: a strict total order on n elements with no least element. UNSAT.
    Variable for (i, j), i != j, means i < j."""
    if n < 1:
        raise ValueError("n must be >= 1")
    var: dict[tuple[int, int], int] = {}
    for i in range(n):
        for j in range(n):
            if i != j:
                var[i, j] = len(var) + 1
    clauses: Clauses = []
    for i, j in combinations(range(n), 2):
        clauses.append([-var[i, j], -var[j, i]])  # antisymmetric
        clauses.append([var[i, j], var[j, i]])  # total
    for i in range(n):
        for j in range(n):
            for k in range(n):
                if len({i, j, k}) == 3:
                    clauses.append([-var[i, j], -var[j, k], var[i, k]])  # transitive
    for j in range(n):
        clauses.append([var[i, j] for i in range(n) if i != j])  # j is not the least
    return clauses


def multiplier_circuit(bits_p: int, bits_q: int) -> tuple[Circuit, list[int], list[int], list[int]]:
    """Array multiplier: returns (circuit with no designated output, p input
    nodes, q input nodes, product nodes from least significant)."""
    c = Circuit(bits_p + bits_q)
    p = list(range(bits_p))
    q = list(range(bits_p, bits_p + bits_q))
    zero = c.add(0, p[0], q[0])  # the constant 0 gate
    acc: list[int] = []
    for j, qj in enumerate(q):
        row = [c.add("and", pi, qj) for pi in p]
        shifted = [zero] * j + row
        if not acc:
            acc = shifted
            continue
        width = max(len(acc), len(shifted)) + 1
        a = acc + [zero] * (width - len(acc))
        b = shifted + [zero] * (width - len(shifted))
        carry = zero
        out = []
        for x, y in zip(a, b):
            xy = c.add("xor", x, y)
            out.append(c.add("xor", xy, carry))
            carry = c.add("or", c.add("and", x, y), c.add("and", xy, carry))
        acc = out
    return c, p, q, acc


def factoring_cnf(N: int, bits: int | None = None) -> tuple[Clauses, list[int], list[int]]:
    """CNF that is satisfiable iff N = p * q with 2 <= p, q (both with ``bits``
    bits, default one less than N's bit length). Returns (clauses, p variables, q variables),
    least significant bit first. A satisfying assignment is a factorisation."""
    if N < 2:
        raise ValueError("N must be >= 2")
    b = bits or max(2, N.bit_length() - 1)  # a factor >= 2 of N has fewer bits than N
    circ, p, q, prod = multiplier_circuit(b, b)
    eq_nodes = []
    for i, node in enumerate(prod):
        want = (N >> i) & 1
        eq_nodes.append(circ.add("and", node, node) if want else circ.add("nor", node, node))
    if (1 << len(prod)) <= N:
        raise ValueError("bits too small for N")
    # p != 1 and q != 1: some bit above the lowest is set
    def at_least_two(xs: list[int]) -> int:
        node = circ.add(0, xs[0], xs[0])  # constant 0
        for x in xs[1:]:
            node = circ.add("or", node, x)
        return node

    conds = [*eq_nodes, at_least_two(p), at_least_two(q)]
    node = conds[0]
    for x in conds[1:]:
        node = circ.add("and", node, x)
    clauses, _ = to_cnf(circ, True)
    return clauses, [x + 1 for x in p], [x + 1 for x in q]


def is_probable_prime(n: int) -> bool:
    """Deterministic Miller-Rabin for n < 3.3e24."""
    if n < 2:
        return False
    small = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41)
    for pr in small:
        if n % pr == 0:
            return n == pr
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for a in small:
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def random_semiprime(bits: int, seed: int = 0) -> int:
    """Product of two random primes of ``bits`` bits each (bits >= 2)."""
    if bits < 2:
        raise ValueError("bits must be >= 2")
    rng = random.Random(seed)

    def prime() -> int:
        while True:
            x = rng.randrange(1 << (bits - 1), 1 << bits) | 1
            if is_probable_prime(x):
                return x

    return prime() * prime()


# --------------------------------------------------------------------------
# Registry
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Family:
    name: str
    sizes: tuple[int, ...]
    make: Callable[[int, int], Instance]
    size_label: str
    description: str


def _random3(n: int, seed: int) -> Instance:
    return Instance("random-3sat", n, seed, random_3sat_threshold(n, seed), None,
                    f"{n} variables, ratio {THRESHOLD_3SAT}")


def _planted(n: int, seed: int) -> Instance:
    clauses, _ = planted_ksat(n, round(THRESHOLD_3SAT * n), 3, seed)
    return Instance("planted-3sat", n, seed, clauses, True, "satisfiable by construction")


def _php(n: int, seed: int) -> Instance:
    return Instance("pigeonhole", n, seed, pigeonhole(n), False, f"{n + 1} pigeons, {n} holes")


def _tseitin(n: int, seed: int) -> Instance:
    return Instance("tseitin", n, seed, tseitin_random(n, seed), False,
                    f"random 3-regular graph on {n} vertices, odd charge")


def _ordering(n: int, seed: int) -> Instance:
    return Instance("ordering", n, seed, ordering_principle(n), False, f"{n} elements")


def _factoring(bits: int, seed: int) -> Instance:
    # alternate semiprimes (SAT) and primes (UNSAT) so both answers are tested
    if seed % 2 == 0:
        N = random_semiprime(bits, seed)
        clauses, _, _ = factoring_cnf(N)
        return Instance("factoring", bits, seed, clauses, True, f"N = {N}, a product of two {bits}-bit primes")
    rng = random.Random(seed)
    while True:
        N = rng.randrange(1 << (2 * bits - 1), 1 << (2 * bits)) | 1
        if is_probable_prime(N):
            break
    clauses, _, _ = factoring_cnf(N)
    return Instance("factoring", bits, seed, clauses, False, f"N = {N} is prime")


def _random2(n: int, seed: int) -> Instance:
    return Instance("random-2sat", n, seed, random_ksat(n, n, 2, seed), None, f"{n} variables, ratio 1.0")


FAMILIES: dict[str, Family] = {
    f.name: f for f in (
        Family("random-3sat", (10, 20, 30, 40, 50, 60, 80, 100, 125, 150), _random3, "variables",
               "random 3-SAT at the satisfiability threshold"),
        Family("planted-3sat", (10, 20, 30, 40, 50, 60, 80, 100, 125, 150), _planted, "variables",
               "satisfiable random 3-SAT with a hidden solution"),
        Family("pigeonhole", (2, 3, 4, 5, 6, 7, 8, 9, 10), _php, "holes",
               "pigeonhole principle, exponential for resolution"),
        Family("tseitin", (6, 8, 10, 12, 14, 16, 18, 20, 24, 28), _tseitin, "vertices",
               "parity on a random 3-regular graph, exponential for resolution"),
        Family("ordering", (3, 4, 5, 6, 7, 8, 9, 10), _ordering, "elements",
               "least-element principle, polynomial resolution but wide"),
        Family("factoring", (2, 3, 4, 5, 6, 7, 8), _factoring, "bits per factor",
               "multiplier circuits: SAT iff N is composite"),
        Family("random-2sat", (10, 20, 40, 80, 160, 320), _random2, "variables",
               "control: 2-SAT is solvable in polynomial time"),
    )
}


def generate(family: str, size: int, seed: int = 0) -> Instance:
    """One instance of a named family."""
    if family not in FAMILIES:
        raise ValueError(f"unknown family {family!r}; choose from {', '.join(FAMILIES)}")
    return FAMILIES[family].make(size, seed)
