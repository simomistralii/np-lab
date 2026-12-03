"""Graph problems. A graph is (n, edges) with vertices 0..n-1 and edges as (u, v) pairs."""
from itertools import combinations


def is_vertex_cover(edges, cover):
    s = set(cover)
    return all(u in s or v in s for u, v in edges)


def vertex_cover_brute_force(n, edges):
    """O(2^n) exact minimum vertex cover."""
    for r in range(n + 1):
        for c in combinations(range(n), r):
            if is_vertex_cover(edges, c):
                return list(c)


def vertex_cover_2approx(n, edges):
    """Classic maximal-matching heuristic: never more than twice the optimum."""
    cover = set()
    for u, v in edges:
        if u not in cover and v not in cover:
            cover.update((u, v))
    return sorted(cover)


def is_proper_coloring(edges, colors):
    return all(colors[u] != colors[v] for u, v in edges)


def graph_coloring(n, edges, k):
    """Backtracking k-coloring. Returns a list of colors (0..k-1) or None."""
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    colors = [-1] * n

    def rec(i):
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


def chromatic_number(n, edges):
    """Smallest k such that the graph is k-colorable (exponential)."""
    for k in range(1, n + 1):
        if graph_coloring(n, edges, k) is not None:
            return k
    return 0


def max_clique(n, edges):
    """Maximum clique with Bron-Kerbosch and pivoting. Returns a sorted list."""
    adj = {i: set() for i in range(n)}
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    best = []

    def bk(r, p, x):
        nonlocal best
        if not p and not x:
            if len(r) > len(best):
                best = sorted(r)
            return
        pivot = max(p | x, key=lambda u: len(adj[u] & p))
        for v in list(p - adj[pivot]):
            bk(r | {v}, p & adj[v], x & adj[v])
            p = p - {v}
            x = x | {v}

    bk(set(), set(range(n)), set())
    return best


def max_clique_brute_force(n, edges):
    es = {frozenset(e) for e in edges}
    for r in range(n, 0, -1):
        for c in combinations(range(n), r):
            if all(frozenset(p) in es for p in combinations(c, 2)):
                return list(c)
    return []
