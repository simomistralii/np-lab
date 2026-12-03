"""Learned TSP edge scoring.

A small MLP is trained on small instances (optimal tours from Held-Karp) to predict
which edges belong to an optimal tour. A tour is then built by adding edges in order
of predicted probability (never creating a premature cycle or a degree-3 city), and
optionally polished with 2-opt.

The honest comparison baseline is `tsp_greedy_edge`, the same construction ordered by
plain distance. The learned model has to beat that to be worth anything.
Tours are always valid; the model only affects quality."""
import numpy as np

from ..tsp import (
    mst_lower_bound,
    random_euclidean,
    tour_cost,
    tsp_held_karp,
    tsp_two_opt,
)
from .model import MLP, Standardizer

K = 5


def _mst_edges(d):
    n = len(d)
    in_tree, best, edges = {0}, {j: (d[0][j], 0) for j in range(1, n)}, set()
    while best:
        j = min(best, key=lambda k: best[k][0])
        edges.add(frozenset((j, best.pop(j)[1])))
        in_tree.add(j)
        for k in best:
            if d[j][k] < best[k][0]:
                best[k] = (d[j][k], j)
    return edges


def edge_features(d):
    """Return (list of (i, j) pairs with i < j, feature matrix). Features are scale-free."""
    n = len(d)
    D = np.array(d, dtype=float)
    scale = max(D[np.triu_indices(n, 1)].mean(), 1e-9)
    order = np.argsort(D + np.eye(n) * 1e18, axis=1)
    rank = np.zeros((n, n))
    for i in range(n):
        for r, j in enumerate(order[i][:n - 1]):
            rank[i, j] = r
    nn1 = np.array([D[i][order[i][0]] for i in range(n)])
    nn2 = np.array([D[i][order[i][1]] if n > 2 else D[i][order[i][0]] for i in range(n)])
    mst = _mst_edges(d)
    pairs, rows = [], []
    for i in range(n):
        for j in range(i + 1, n):
            lo, hi = sorted((rank[i, j], rank[j, i]))
            rows.append([D[i, j] / scale, D[i, j] / max(nn1[i], 1e-9), D[i, j] / max(nn1[j], 1e-9),
                         D[i, j] / max(nn2[i], 1e-9) + D[i, j] / max(nn2[j], 1e-9),
                         lo / n, hi / n, float(lo < K), float(hi < K),
                         float(frozenset((i, j)) in mst)])
            pairs.append((i, j))
    return pairs, np.array(rows)


def build_tour(d, edge_order):
    """Greedy edge construction: take edges in the given order if they keep every degree
    at most 2 and make no early cycle, then close the remaining path."""
    n = len(d)
    if n == 1:
        return [0, 0]
    deg, parent, adj = [0] * n, list(range(n)), [[] for _ in range(n)]

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    taken = 0
    for i, j in edge_order:
        if taken == n - 1:
            break
        if deg[i] < 2 and deg[j] < 2 and find(i) != find(j):
            parent[find(i)] = find(j)
            deg[i] += 1
            deg[j] += 1
            adj[i].append(j)
            adj[j].append(i)
            taken += 1
    start = next(i for i in range(n) if deg[i] < 2)
    path, prev, cur = [start], None, start
    while len(path) < n:
        nxt = next(x for x in adj[cur] if x != prev)
        path.append(nxt)
        prev, cur = cur, nxt
    k = path.index(0)
    path = [*path[k:], *path[:k]]
    if n > 2 and path[1] > path[-1]:
        path = [0, *path[1:][::-1]]
    return [*path, 0]


def tsp_greedy_edge(d):
    """Classic greedy-edge heuristic: shortest edges first. Baseline for the learned model."""
    n = len(d)
    order = sorted((d[i][j], i, j) for i in range(n) for j in range(i + 1, n))
    tour = build_tour(d, [(i, j) for _, i, j in order])
    return tour_cost(d, tour), tour


class LearnedTSP:
    def fit(self, count=600, sizes=(8, 9, 10, 11), seed=0, epochs=300):
        X, y = [], []
        for t in range(count):
            n = sizes[t % len(sizes)]
            d = random_euclidean(n, seed=seed * 100003 + t, size=1000)
            _, tour = tsp_held_karp(d)
            opt = {frozenset(e) for e in zip(tour, tour[1:])}
            pairs, F = edge_features(d)
            X.append(F)
            y.extend(1.0 if frozenset(p) in opt else 0.0 for p in pairs)
        X = np.vstack(X)
        y = np.array(y)
        self.scaler = Standardizer().fit(X)
        self.model = MLP([X.shape[1], 24, 12, 1], seed=seed)
        w = {0: 1.0, 1: float((1 - y.mean()) / max(y.mean(), 1e-9)) ** 0.5}
        self.final_loss = self.model.fit(self.scaler.transform(X), y, epochs=epochs, lr=0.01,
                                         seed=seed, class_weight=w)
        return self

    def edge_probs(self, d):
        pairs, F = edge_features(d)
        return pairs, self.model.predict_proba(self.scaler.transform(F))

    def solve(self, d, polish=False):
        """Returns (cost, tour). polish=True finishes with 2-opt."""
        if len(d) <= 3:
            from ..tsp import tsp_brute_force
            return tsp_brute_force(d)
        pairs, p = self.edge_probs(d)
        order = [pairs[i] for i in np.argsort(-p, kind="stable")]
        tour = build_tour(d, order)
        if polish:
            return tsp_two_opt(d, tour)
        return tour_cost(d, tour), tour


def evaluate(model, n_values=(10, 12), instances=30, seed=777, large=(40,), large_instances=10):
    """Held-out comparison. For small n the gap is vs the exact optimum; for large n it
    is vs the MST lower bound (so the gap is an upper bound on the true gap)."""
    from ..tsp import tsp_nearest_neighbor
    out = {}
    for n in list(n_values) + list(large):
        exact = n in n_values
        cnt = instances if exact else large_instances
        acc = {k: [] for k in ("nearest_neighbor", "greedy_edge", "learned", "two_opt", "learned+2opt")}
        for t in range(cnt):
            d = random_euclidean(n, seed=seed + 1000 * n + t, size=1000)
            ref = tsp_held_karp(d)[0] if exact else mst_lower_bound(d)
            res = {"nearest_neighbor": tsp_nearest_neighbor(d)[0], "greedy_edge": tsp_greedy_edge(d)[0],
                   "learned": model.solve(d)[0], "two_opt": tsp_two_opt(d)[0],
                   "learned+2opt": model.solve(d, polish=True)[0]}
            for k, v in res.items():
                acc[k].append(v / ref - 1)
        out[n] = {"reference": "optimal" if exact else "MST lower bound",
                  **{k: float(np.mean(v)) for k, v in acc.items()}}
    return out
