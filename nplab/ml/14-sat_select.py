"""Learned per-instance SAT solver selection (an algorithm portfolio).

Two solvers: DPLL (complete) and WalkSAT (incomplete, then DPLL as fallback when it
gives up). A small MLP looks at cheap formula features and predicts which is cheaper.
Whatever it predicts, answers stay correct: SAT answers are checked, and UNSAT is only
ever reported by the complete DPLL solver. The model only affects speed.

Cost is counted in deterministic steps (DPLL search nodes, WalkSAT flips), not seconds,
so results are reproducible. It is an approximation of real running time."""
import random
from typing import ClassVar

import numpy as np

from ..sat import _num_vars, check_sat, random_ksat
from .model import MLP, Standardizer

WALKSAT_FLIPS = 300
FEATURE_NAMES = ["n_vars", "n_clauses", "ratio", "mean_len", "frac_pos", "occ_std", "occ_max",
                 "frac_binary", "frac_pure"]


def features(clauses):
    """Cheap numeric features of a CNF formula."""
    n = max(_num_vars(clauses), 1)
    m = max(len(clauses), 1)
    lits = [lit for c in clauses for lit in c]
    occ = np.zeros(n + 1)
    pos = np.zeros(n + 1)
    neg = np.zeros(n + 1)
    for lit in lits:
        occ[abs(lit)] += 1
        (pos if lit > 0 else neg)[abs(lit)] += 1
    used = occ[1:] > 0
    pure = ((pos[1:] == 0) | (neg[1:] == 0)) & used
    return [float(n), float(len(clauses)), len(clauses) / n,
            len(lits) / m, (sum(1 for lit in lits if lit > 0) / len(lits)) if lits else 0.5,
            float(occ[1:].std() / max(occ[1:].mean(), 1e-9)), float(occ.max()),
            sum(1 for c in clauses if len(c) <= 2) / m,
            float(pure.sum() / max(used.sum(), 1))]


def dpll_counted(clauses):
    """DPLL like nplab.dpll, also returning the number of search nodes visited."""
    n = _num_vars(clauses)
    counter = [0]

    def assign_lit(cls, lit, a):
        a[abs(lit)] = lit > 0
        out = []
        for c in cls:
            if lit in c:
                continue
            r = [x for x in c if x != -lit]
            if not r:
                return None
            out.append(r)
        return out

    def rec(cls, a):
        counter[0] += 1
        while True:
            unit = next((c[0] for c in cls if len(c) == 1), None)
            if unit is None:
                break
            cls = assign_lit(cls, unit, a)
            if cls is None:
                return None
        if not cls:
            return a
        lit = cls[0][0]
        for ch in (lit, -lit):
            a2 = dict(a)
            new = assign_lit(cls, ch, a2)
            if new is not None:
                r = rec(new, a2)
                if r is not None:
                    return r
        return None

    res = rec([list(c) for c in clauses], {})
    if res is None:
        return None, counter[0]
    return {v: res.get(v, False) for v in range(1, n + 1)}, counter[0]


def walksat_counted(clauses, max_flips=WALKSAT_FLIPS, p=0.4, seed=0):
    """Single-run WalkSAT returning (assignment or None, flips used)."""
    n = _num_vars(clauses)
    rng = random.Random(seed)
    if not clauses:
        return {v: False for v in range(1, n + 1)}, 0
    a = {v: rng.random() < 0.5 for v in range(1, n + 1)}
    def sat(c):
        return any(a[abs(lit)] == (lit > 0) for lit in c)
    for flips in range(max_flips + 1):
        unsat = [c for c in clauses if not sat(c)]
        if not unsat:
            return a, flips
        if flips == max_flips:
            break
        c = rng.choice(unsat)
        if rng.random() < p:
            v = abs(rng.choice(c))
        else:
            def broken(var):
                a[var] = not a[var]
                k = sum(1 for cl in clauses if not sat(cl))
                a[var] = not a[var]
                return k
            v = min((abs(lit) for lit in c), key=broken)
        a[v] = not a[v]
    return None, max_flips


def strategy_costs(clauses, seed=0):
    """Step cost of each strategy on this formula: {'dpll': ..., 'walksat': ...}.
    'walksat' means WalkSAT first, then DPLL if WalkSAT fails to find a model."""
    _, nodes = dpll_counted(clauses)
    a, flips = walksat_counted(clauses, seed=seed)
    return {"dpll": nodes, "walksat": flips if a is not None else flips + nodes}


def random_instance(rng):
    """Training/evaluation instance distribution: random k-SAT across a wide range of
    clause/variable ratios, so both easy and hard regions appear."""
    n = rng.randint(10, 28)
    k = rng.choice([3, 3, 3, 4])
    ratio = rng.uniform(1.5, 7.0) * (3 / k) * 1.0
    m = max(2, round(ratio * n))
    return random_ksat(n, m, k, seed=rng.randrange(10 ** 9))


def make_dataset(count, seed=0):
    rng = random.Random(seed)
    X, y, costs = [], [], []
    for i in range(count):
        cl = random_instance(rng)
        c = strategy_costs(cl, seed=i)
        X.append(features(cl))
        y.append(0 if c["dpll"] <= c["walksat"] else 1)
        costs.append(c)
    return np.array(X), np.array(y), costs


class SolverSelector:
    """Learned chooser between 'dpll' and 'walksat'."""

    NAMES: ClassVar[list[str]] = ["dpll", "walksat"]

    def fit(self, count=600, seed=0, epochs=200):
        X, y, _costs = make_dataset(count, seed)
        self.scaler = Standardizer().fit(X)
        self.model = MLP([X.shape[1], 16, 2], seed=seed)
        self.final_loss = self.model.fit(self.scaler.transform(X), y, epochs=epochs, lr=0.01, seed=seed)
        return self

    def predict(self, clauses):
        x = self.scaler.transform([features(clauses)])
        return self.NAMES[int(np.argmax(self.model.predict_proba(x)[0]))]

    def solve(self, clauses, seed=0):
        """Returns (assignment or None, strategy_used, steps). Always correct."""
        choice = self.predict(clauses)
        if choice == "walksat":
            a, flips = walksat_counted(clauses, seed=seed)
            if a is not None:
                assert check_sat(clauses, a)
                return a, "walksat", flips
            a, nodes = dpll_counted(clauses)
            return a, "walksat->dpll", flips + nodes
        a, nodes = dpll_counted(clauses)
        return a, "dpll", nodes


def evaluate(selector, count=200, seed=12345):
    """Held-out evaluation. Returns total steps per strategy plus selector accuracy."""
    rng = random.Random(seed)
    tot = {"dpll": 0, "walksat": 0, "selector": 0, "oracle": 0}
    correct = 0
    for i in range(count):
        cl = random_instance(rng)
        c = strategy_costs(cl, seed=i)
        pick = selector.predict(cl)
        tot["dpll"] += c["dpll"]
        tot["walksat"] += c["walksat"]
        tot["selector"] += c[pick]
        tot["oracle"] += min(c.values())
        correct += c[pick] == min(c.values())
    tot["accuracy"] = correct / count
    return tot
