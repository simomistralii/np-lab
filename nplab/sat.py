"""SAT solvers. A formula is a list of clauses; a clause is a list of non-zero
ints (DIMACS style): 3 means x3, -3 means NOT x3."""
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
