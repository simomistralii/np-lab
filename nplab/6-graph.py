"""Graph problems. A graph is (n, edges) with vertices 0..n-1 and edges as (u, v) pairs."""
from __future__ import annotations

from collections.abc import Sequence
from itertools import combinations

Edges = Sequence[tuple[int, int]]


def _validate_graph(n: int, edges: Edges) -> None:
    if n < 0:
        raise ValueError("n must be non-negative")
    for u, v in edges:
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"edge ({u}, {v}) out of range for {n} vertices")
        if u == v:
            raise ValueError(f"self-loop ({u}, {v}) is not supported")


def _adjacency(n: int, edges: Edges) -> list[set[int]]:
    adj: list[set[int]] = [set() for _ in range(n)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    return adj


def complement_edges(n: int, edges: Edges) -> list[tuple[int, int]]:
    """Edges of the complement graph (no self-loops)."""
    _validate_graph(n, edges)
    es = {frozenset(e) for e in edges}
    return [(u, v) for u, v in combinations(range(n), 2) if frozenset((u, v)) not in es]


def is_vertex_cover(edges: Edges, cover: Sequence[int]) -> bool:
    s = set(cover)
    return all(u in s or v in s for u, v in edges)


def vertex_cover_brute_force(n: int, edges: Edges) -> list[int] | None:
    """O(2^n) exact minimum vertex cover. Returns a smallest cover (empty graph
    gives the empty cover)."""
    _validate_graph(n, edges)
    for r in range(n + 1):
        for c in combinations(range(n), r):
            if is_vertex_cover(edges, c):
                return list(c)
    return None


def vertex_cover_2approx(n: int, edges: Edges) -> list[int]:
    """The standard 2-approximation via maximal matching: greedily build a
    maximal matching and take both endpoints of every matched edge. The matched
    edges are disjoint, so any cover needs at least one vertex per edge, which
    proves the result is at most twice the optimum."""
    _validate_graph(n, edges)
    cover: set[int] = set()
    for u, v in edges:
        if u not in cover and v not in cover:
            cover.update((u, v))
    return sorted(cover)


def is_independent_set(edges: Edges, indep: Sequence[int]) -> bool:
    """True if no edge has both endpoints in `indep`."""
    s = set(indep)
    return all(not (u in s and v in s) for u, v in edges)


def max_independent_set(n: int, edges: Edges) -> list[int]:
    """Maximum independent set, computed as a maximum clique of the complement
    graph (Bron-Kerbosch). Exponential in the worst case."""
    _validate_graph(n, edges)
    return max_clique(n, complement_edges(n, edges))


def max_independent_set_brute_force(n: int, edges: Edges) -> list[int]:
    """O(2^n) exact maximum independent set, for cross-checking."""
    _validate_graph(n, edges)
    for r in range(n, -1, -1):
        for c in combinations(range(n), r):
            if is_independent_set(edges, c):
                return list(c)
    return []


def is_proper_coloring(edges: Edges, colors: Sequence[int]) -> bool:
    return all(colors[u] != colors[v] for u, v in edges)


def graph_coloring(n: int, edges: Edges, k: int) -> list[int] | None:
    """Backtracking k-coloring. Returns a list of colors (0..k-1) or None.
    k = 0 gives None unless the graph has no vertices (the empty graph is
    0-colorable)."""
    _validate_graph(n, edges)
    if k < 0:
        raise ValueError("k must be non-negative")
    if k == 0:
        return [] if n == 0 else None
    adj: list[list[int]] = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    colors = [-1] * n

    def rec(i: int) -> bool:
        if i == n:
            return True
        for c in range(k):
            if all(colors[j] != c for j in adj[i]):
                colors[i] = c
                if rec(i + 1):
                    return True
                colors[i] = -1
        return False

    return list(colors) if rec(0) else None


def chromatic_number(n: int, edges: Edges) -> int:
    """Smallest k such that the graph is k-colorable (exponential). Returns 0
    for the empty graph with no vertices."""
    _validate_graph(n, edges)
    for k in range(1, n + 1):
        if graph_coloring(n, edges, k) is not None:
            return k
    return 0


def max_clique(n: int, edges: Edges) -> list[int]:
    """Maximum clique with Bron-Kerbosch and pivoting. Returns a sorted list."""
    _validate_graph(n, edges)
    adj = _adjacency(n, edges)
    adj_d = {i: adj[i] for i in range(n)}
    best: list[int] = []

    def bk(r: set[int], p: set[int], x: set[int]) -> None:
        nonlocal best
        if not p and not x:
            if len(r) > len(best):
                best = sorted(r)
            return
        pivot = max(p | x, key=lambda u: len(adj_d[u] & p))
        for v in list(p - adj_d[pivot]):
            bk(r | {v}, p & adj_d[v], x & adj_d[v])
            p = p - {v}
            x = x | {v}

    bk(set(), set(range(n)), set())
    return best


def max_clique_brute_force(n: int, edges: Edges) -> list[int]:
    """O(2^n) exact maximum clique, for cross-checking."""
    _validate_graph(n, edges)
    es = {frozenset(e) for e in edges}
    for r in range(n, 0, -1):
        for c in combinations(range(n), r):
            if all(frozenset(p) in es for p in combinations(c, 2)):
                return list(c)
    return []


def is_hamiltonian_cycle(n: int, edges: Edges, cycle: Sequence[int]) -> bool:
    """True if cycle visits every vertex exactly once and returns to its start,
    using only real edges."""
    if n == 1:
        return list(cycle) == [0, 0]
    if len(cycle) != n + 1 or cycle[0] != cycle[-1]:
        return False
    if sorted(cycle[:-1]) != list(range(n)):
        return False
    es = {frozenset(e) for e in edges}
    return all(frozenset((u, v)) in es for u, v in zip(cycle, cycle[1:]))


def hamiltonian_cycle(n: int, edges: Edges) -> list[int] | None:
    """Exact backtracking search for a Hamiltonian cycle (NP-complete). Returns
    the cycle (starting and ending at 0) or None. Only practical for small
    graphs."""
    _validate_graph(n, edges)
    if n == 0:
        return None
    if n == 1:
        return [0, 0]
    adj = _adjacency(n, edges)
    path = [0]
    seen = {0}

    def rec(v: int) -> bool:
        if len(path) == n:
            return 0 in adj[v]
        for w in sorted(adj[v]):
            if w not in seen:
                seen.add(w)
                path.append(w)
                if rec(w):
                    return True
                path.pop()
                seen.discard(w)
        return False

    if rec(0):
        return [*path, 0]
    return None
