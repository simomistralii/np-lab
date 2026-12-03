"""Structured instance families with known answers.

Random instances are easy to generate but hide structure. These families have
provable properties, so solvers can be checked against ground truth and
benchmarked on instances that behave differently from random ones.
"""
from __future__ import annotations

import random
from itertools import combinations

from .sat import Clauses

Edges = list[tuple[int, int]]


def pigeonhole(holes: int) -> Clauses:
    """PHP(holes+1, holes): holes+1 pigeons into `holes` holes. Always UNSAT
    (pigeonhole principle). Resolution proofs of it are exponentially long."""
    if holes < 1:
        raise ValueError("holes must be >= 1")
    pigeons = holes + 1

    def var(p: int, h: int) -> int:
        return p * holes + h + 1

    clauses: Clauses = [[var(p, h) for h in range(holes)] for p in range(pigeons)]
    for h in range(holes):
        for p, q in combinations(range(pigeons), 2):
            clauses.append([-var(p, h), -var(q, h)])
    return clauses


def xor_chain(n: int, satisfiable: bool = True) -> Clauses:
    """x1 xor x2 = 1, x2 xor x3 = 1, ... encoded in CNF. The chain alone is SAT
    (alternating values). Closing it into a cycle with odd length makes it UNSAT:
    with satisfiable=False the cycle edge xn xor x1 = 1 is added for odd n, and
    n must be odd. With satisfiable=True and n even the cycle is closed too (SAT)."""
    if n < 2:
        raise ValueError("n must be >= 2")
    if not satisfiable and n % 2 == 0:
        raise ValueError("an odd cycle is needed for UNSAT: use odd n")
    clauses: Clauses = []

    def neq(a: int, b: int) -> None:
        clauses.append([a, b])
        clauses.append([-a, -b])

    for i in range(1, n):
        neq(i, i + 1)
    if (not satisfiable) or n % 2 == 0:
        neq(n, 1)
    return clauses


def planted_ksat(n: int, m: int, k: int = 3, seed: int = 0) -> tuple[Clauses, dict[int, bool]]:
    """Random k-SAT that is satisfiable by construction. Returns (clauses, hidden model).
    Every clause is rejected unless the hidden assignment satisfies it."""
    if n < 1 or m < 0 or k < 1:
        raise ValueError("need n >= 1, m >= 0, k >= 1")
    rng = random.Random(seed)
    k = min(k, n)
    model = {v: rng.random() < 0.5 for v in range(1, n + 1)}
    clauses: Clauses = []
    while len(clauses) < m:
        vs = rng.sample(range(1, n + 1), k)
        c = [v if rng.random() < 0.5 else -v for v in vs]
        if any(model[abs(x)] == (x > 0) for x in c):
            clauses.append(c)
    return clauses, model


def path_graph(n: int) -> tuple[int, Edges]:
    """Path on n vertices: chromatic number 2 (n>=2), max independent set ceil(n/2)."""
    return n, [(i, i + 1) for i in range(n - 1)]


def cycle_graph(n: int) -> tuple[int, Edges]:
    """Cycle C_n (n>=3): chromatic number 2 if n even else 3; Hamiltonian."""
    if n < 3:
        raise ValueError("n must be >= 3")
    return n, [(i, (i + 1) % n) for i in range(n)]


def complete_graph(n: int) -> tuple[int, Edges]:
    """K_n: chromatic number n, clique number n, independence number 1 (n>=1)."""
    return n, list(combinations(range(n), 2))


def complete_bipartite(a: int, b: int) -> tuple[int, Edges]:
    """K_{a,b}: chromatic number 2, max independent set max(a,b), min vertex cover min(a,b)."""
    return a + b, [(i, a + j) for i in range(a) for j in range(b)]


def grid_graph(rows: int, cols: int) -> tuple[int, Edges]:
    """rows x cols grid: bipartite (chromatic number 2), independence number ceil(rows*cols/2)."""
    def idx(r: int, c: int) -> int:
        return r * cols + c

    edges: Edges = []
    for r in range(rows):
        for c in range(cols):
            if c + 1 < cols:
                edges.append((idx(r, c), idx(r, c + 1)))
            if r + 1 < rows:
                edges.append((idx(r, c), idx(r + 1, c)))
    return rows * cols, edges


def petersen_graph() -> tuple[int, Edges]:
    """Petersen graph: 10 vertices, chromatic number 3, independence number 4,
    clique number 2, not Hamiltonian."""
    outer = [(i, (i + 1) % 5) for i in range(5)]
    spokes = [(i, i + 5) for i in range(5)]
    inner = [(5 + i, 5 + (i + 2) % 5) for i in range(5)]
    return 10, outer + spokes + inner
