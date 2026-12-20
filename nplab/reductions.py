"""Polynomial-time reductions between NP-complete problems.

A reduction transforms an instance of problem A into an instance of problem B
so that solving B answers A, and the transformation itself runs in polynomial
time. Reductions are why NP-complete problems stand or fall together: a
polynomial algorithm for any one of them would give a polynomial algorithm for
all of NP (so P = NP). These helpers are small, exact, and tested.

Nothing here is a proof about P vs NP; it is the standard machinery used to
*define* NP-completeness, applied to tiny instances."""
from __future__ import annotations

from collections.abc import Sequence

from .graph import Edges, _validate_graph, is_independent_set, is_vertex_cover
from .sat import Clauses, _validate_clauses


def vertex_cover_complement(n: int, edges: Edges, cover: Sequence[int]) -> list[int]:
    """Vertex cover <-> independent set: C is a vertex cover of G iff V \\ C is
    an independent set of G. So G has a vertex cover of size <= k iff it has an
    independent set of size >= n - k. This returns V \\ C."""
    _validate_graph(n, edges)
    c = set(cover)
    if any(not 0 <= v < n for v in c):
        raise ValueError("cover contains a vertex out of range")
    return sorted(set(range(n)) - c)


def independent_set_complement(n: int, edges: Edges, indep: Sequence[int]) -> list[int]:
    """The other direction: V \\ I is a vertex cover iff I is independent."""
    _validate_graph(n, edges)
    s = set(indep)
    if any(not 0 <= v < n for v in s):
        raise ValueError("independent set contains a vertex out of range")
    return sorted(set(range(n)) - s)


def cover_iff_independent(n: int, edges: Edges, cover: Sequence[int]) -> bool:
    """Checks the reduction both ways: cover is a vertex cover iff its
    complement is an independent set."""
    return is_vertex_cover(edges, cover) == is_independent_set(
        edges, vertex_cover_complement(n, edges, cover))


def sat3_to_independent_set(clauses: Clauses) -> tuple[int, list[tuple[int, int]], int]:
    """The classic 3-SAT -> independent set reduction.

    Given a 3-CNF formula with m clauses, build a graph with one vertex per
    literal occurrence (3m vertices, vertex 3*j+t is occurrence t of clause j):

      * triangle edges: the three occurrences of one clause are all connected,
        so an independent set picks at most one literal per clause;
      * conflict edges: occurrences of x and NOT x are connected, so an
        independent set never picks contradictory literals.

    The formula is satisfiable iff the graph has an independent set of size m.
    Returns (n_vertices, edges, m)."""
    _validate_clauses(clauses)
    if any(len(c) != 3 for c in clauses):
        raise ValueError("sat3_to_independent_set needs exactly 3 literals per clause")
    m = len(clauses)
    edges: list[tuple[int, int]] = []
    for j in range(m):
        a, b, c = 3 * j, 3 * j + 1, 3 * j + 2
        edges += [(a, b), (a, c), (b, c)]
    for j1 in range(m):
        for j2 in range(j1 + 1, m):
            for t1 in range(3):
                for t2 in range(3):
                    if clauses[j1][t1] == -clauses[j2][t2]:
                        edges.append((3 * j1 + t1, 3 * j2 + t2))
    return 3 * m, edges, m


def sat_to_3sat(clauses: Clauses) -> Clauses:
    """Any CNF to an equisatisfiable CNF with exactly 3 literals per clause.

    Short clauses repeat a literal ([a] -> [a, a, a], [a, b] -> [a, a, b]);
    long clauses are split with fresh variables
    ([a, b, c, d] -> [a, b, y], [-y, c, d]). A model of the result restricted to
    the original variables is a model of the input. The empty clause has no
    3-literal form, so it raises."""
    _validate_clauses(clauses)
    nxt = max((abs(x) for c in clauses for x in c), default=0)
    out: Clauses = []
    for c in clauses:
        if not c:
            raise ValueError("the empty clause is unsatisfiable and has no 3-literal form")
        if len(c) <= 3:
            out.append([c[0]] * (3 - len(c)) + list(c))
            continue
        rest = list(c)
        nxt += 1
        out.append([rest[0], rest[1], nxt])
        rest = rest[2:]
        while len(rest) > 2:
            nxt += 1
            out.append([-(nxt - 1), rest[0], nxt])
            rest = rest[1:]
        out.append([-nxt, rest[0], rest[1]])
    return out


def sat3_to_subset_sum(clauses: Clauses) -> tuple[list[int], int, list[tuple[int, int]]]:
    """The textbook 3-SAT -> subset sum reduction (Sipser, Theorem 7.56).

    Numbers are written in base 10 with one digit per variable and one per
    clause. Variable i contributes two numbers, t_i (x_i true) and f_i (x_i
    false), each with a 1 in digit i and, in each clause digit, the number of
    times that literal occurs in the clause. Every clause adds two slack
    numbers with a 1 in its digit. The target has 1 in every variable digit and
    3 in every clause digit, and no digit can carry (at most 5 per column).
    Satisfiable iff some subset sums to the target.

    Returns (numbers, target, pairs) where pairs[i-1] = (t_i, f_i) as indices into
    numbers, so a subset maps back to the assignment x_i = (t_i chosen)."""
    _validate_clauses(clauses)
    if any(len(c) != 3 for c in clauses):
        raise ValueError("sat3_to_subset_sum needs exactly 3 literals per clause")
    n = max((abs(x) for c in clauses for x in c), default=0)
    m = len(clauses)
    width = n + m

    def digit(pos: int) -> int:
        return 10 ** (width - 1 - pos)

    numbers: list[int] = []
    pairs: list[tuple[int, int]] = []
    for v in range(1, n + 1):
        t = f = digit(v - 1)
        for j, c in enumerate(clauses):
            t += c.count(v) * digit(n + j)
            f += c.count(-v) * digit(n + j)
        pairs.append((len(numbers), len(numbers) + 1))
        numbers += [t, f]
    for j in range(m):
        numbers += [digit(n + j), digit(n + j)]
    target = sum(digit(i) for i in range(n)) + sum(3 * digit(n + j) for j in range(m))
    return numbers, target, pairs
