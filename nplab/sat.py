"""SAT solvers. A formula is a list of clauses; a clause is a list of non-zero
ints (DIMACS style): 3 means x3, -3 means NOT x3."""
import random
from itertools import product


def _num_vars(clauses):
    return max((abs(l) for c in clauses for l in c), default=0)


def brute_force_sat(clauses):
    """Try all 2^n assignments. Returns {var: bool} or None."""
    n = _num_vars(clauses)
    for bits in product([False, True], repeat=n):
        a = {i + 1: b for i, b in enumerate(bits)}
        if all(any(a[abs(l)] == (l > 0) for l in c) for c in clauses):
            return a
    return None


def dpll(clauses):
    """DPLL with unit propagation. Returns {var: bool} or None."""
    n = _num_vars(clauses)
    res = _dpll([list(c) for c in clauses], {})
    if res is None:
        return None
    return {v: res.get(v, False) for v in range(1, n + 1)}


def _dpll(clauses, assign):
    while True:
        unit = next((c[0] for c in clauses if len(c) == 1), None)
        if unit is None:
            break
        clauses = _assign(clauses, unit, assign)
        if clauses is None:
            return None
    if not clauses:
        return assign
    lit = clauses[0][0]
    for choice in (lit, -lit):
        new_assign = dict(assign)
        new = _assign(clauses, choice, new_assign)
        if new is not None:
            r = _dpll(new, new_assign)
            if r is not None:
                return r
    return None


def _assign(clauses, lit, assign):
    assign[abs(lit)] = lit > 0
    out = []
    for c in clauses:
        if lit in c:
            continue
        reduced = [l for l in c if l != -lit]
        if not reduced:
            return None
        out.append(reduced)
    return out


def check_sat(clauses, assignment):
    """True if the assignment satisfies every clause."""
    return all(any(assignment.get(abs(l), False) == (l > 0) for l in c) for c in clauses)


def count_models(clauses):
    """Count satisfying assignments over all variables (#SAT), by DPLL-style splitting.
    Exponential in the worst case."""
    n = _num_vars(clauses)

    # Simple and obviously correct: split on variables 1..n in order.
    def split(cls, v):
        if any(len(c) == 0 for c in cls):
            return 0
        if v > n:
            return 1
        total = 0
        for choice in (v, -v):
            new = [[l for l in c if l != -choice] for c in cls if choice not in c]
            total += split(new, v + 1)
        return total

    return split([list(c) for c in clauses], 1)


def walksat(clauses, max_flips=10000, p=0.5, seed=0, restarts=5):
    """WalkSAT local search. Incomplete: returns an assignment or None, and None
    does NOT prove the formula is unsatisfiable."""
    n = _num_vars(clauses)
    rng = random.Random(seed)
    if not clauses:
        return {v: False for v in range(1, n + 1)}
    for _ in range(restarts):
        a = {v: rng.random() < 0.5 for v in range(1, n + 1)}
        for _ in range(max_flips):
            unsat = [c for c in clauses if not any(a[abs(l)] == (l > 0) for l in c)]
            if not unsat:
                return a
            c = rng.choice(unsat)
            if rng.random() < p:
                v = abs(rng.choice(c))
            else:
                def broken(var):
                    a[var] = not a[var]
                    k = sum(1 for cl in clauses if not any(a[abs(l)] == (l > 0) for l in cl))
                    a[var] = not a[var]
                    return k
                v = min((abs(l) for l in c), key=broken)
            a[v] = not a[v]
    return None


def random_ksat(n, m, k=3, seed=0):
    """Random k-SAT formula with n variables and m clauses (distinct variables per clause)."""
    rng = random.Random(seed)
    k = min(k, n)
    return [[rng.choice([-1, 1]) * v for v in rng.sample(range(1, n + 1), k)] for _ in range(m)]


def parse_dimacs(text):
    """Parse DIMACS CNF text into a list of clauses."""
    clauses, cur = [], []
    for line in text.splitlines():
        line = line.strip()
        if not line or line[0] in "cp%":
            continue
        for tok in line.split():
            x = int(tok)
            if x == 0:
                clauses.append(cur)
                cur = []
            else:
                cur.append(x)
    if cur:
        clauses.append(cur)
    return clauses


def to_dimacs(clauses):
    """Serialize clauses to DIMACS CNF text."""
    lines = [f"p cnf {_num_vars(clauses)} {len(clauses)}"]
    lines += [" ".join(map(str, c)) + " 0" for c in clauses]
    return "\n".join(lines) + "\n"
