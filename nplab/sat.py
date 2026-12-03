"""SAT solvers. A formula is a list of clauses; a clause is a list of non-zero
ints (DIMACS style): 3 means x3, -3 means NOT x3."""
from __future__ import annotations

import random
from itertools import product

Clauses = list[list[int]]
Assignment = dict[int, bool]


def _validate_clauses(clauses: Clauses) -> None:
    for c in clauses:
        for lit in c:
            if not isinstance(lit, int) or isinstance(lit, bool) or lit == 0:
                raise ValueError(f"invalid literal {lit!r}: literals must be non-zero ints")


def _num_vars(clauses: Clauses) -> int:
    return max((abs(lit) for c in clauses for lit in c), default=0)


def brute_force_sat(clauses: Clauses) -> Assignment | None:
    """Try all 2^n assignments. Returns {var: bool} or None (None means UNSAT)."""
    _validate_clauses(clauses)
    n = _num_vars(clauses)
    for bits in product([False, True], repeat=n):
        a = {i + 1: b for i, b in enumerate(bits)}
        if all(any(a[abs(lit)] == (lit > 0) for lit in c) for c in clauses):
            return a
    return None


def dpll(clauses: Clauses) -> Assignment | None:
    """DPLL with unit propagation, pure-literal elimination and Jeroslow-Wang
    branching. Complete: returns {var: bool}, or None exactly when the formula
    is unsatisfiable."""
    _validate_clauses(clauses)
    n = _num_vars(clauses)
    res = _dpll_improved([list(c) for c in clauses], {})
    if res is None:
        return None
    return {v: res.get(v, False) for v in range(1, n + 1)}


def dpll_basic(clauses: Clauses) -> Assignment | None:
    """The original minimal DPLL: unit propagation only, first-literal branching.
    Kept for comparison and teaching. Complete: None means UNSAT."""
    _validate_clauses(clauses)
    n = _num_vars(clauses)
    res = _dpll_basic([list(c) for c in clauses], {})
    if res is None:
        return None
    return {v: res.get(v, False) for v in range(1, n + 1)}


def _assign(clauses: Clauses, lit: int, assign: Assignment) -> Clauses | None:
    assign[abs(lit)] = lit > 0
    out = []
    for c in clauses:
        if lit in c:
            continue
        reduced = [x for x in c if x != -lit]
        if not reduced:
            return None
        out.append(reduced)
    return out


def _dpll_basic(clauses: Clauses, assign: Assignment) -> Assignment | None:
    if any(len(c) == 0 for c in clauses):
        return None  # an empty clause can never be satisfied
    while True:
        unit = next((c[0] for c in clauses if len(c) == 1), None)
        if unit is None:
            break
        new_clauses = _assign(clauses, unit, assign)
        if new_clauses is None:
            return None
        clauses = new_clauses
    if not clauses:
        return assign
    lit = clauses[0][0]
    for choice in (lit, -lit):
        new_assign = dict(assign)
        new = _assign(clauses, choice, new_assign)
        if new is not None:
            r = _dpll_basic(new, new_assign)
            if r is not None:
                return r
    return None


def _unit_propagate(clauses: Clauses, assign: Assignment) -> Clauses | None:
    while True:
        unit = next((c[0] for c in clauses if len(c) == 1), None)
        if unit is None:
            return clauses
        new_clauses = _assign(clauses, unit, assign)
        if new_clauses is None:
            return None
        clauses = new_clauses


def _pure_literals(clauses: Clauses) -> list[int]:
    seen: set[int] = set()
    for c in clauses:
        seen.update(c)
    return [lit for lit in seen if -lit not in seen]


def _jw_branch(clauses: Clauses) -> int:
    """Jeroslow-Wang branching: score each literal by sum of 2^-len(clause) over
    the clauses it appears in; branch on the variable with the highest combined
    score, positive polarity first on ties. Deterministic."""
    pos: dict[int, float] = {}
    neg: dict[int, float] = {}
    for c in clauses:
        w = 2.0 ** -len(c)
        for lit in c:
            (pos if lit > 0 else neg)[abs(lit)] = (pos if lit > 0 else neg).get(abs(lit), 0.0) + w
    best_var, best_key = 0, (-1.0, -1.0, 0)
    for v in sorted(pos.keys() | neg.keys()):
        p, q = pos.get(v, 0.0), neg.get(v, 0.0)
        key = (p + q, min(p, q), -v)
        if key > best_key:
            best_var, best_key = v, key
    if pos.get(best_var, 0.0) >= neg.get(best_var, 0.0):
        return best_var
    return -best_var


def _dpll_improved(clauses: Clauses, assign: Assignment) -> Assignment | None:
    if any(len(c) == 0 for c in clauses):
        return None  # an empty clause can never be satisfied
    propagated = _unit_propagate(clauses, assign)
    if propagated is None:
        return None
    clauses = propagated
    if not clauses:
        return assign
    pure = _pure_literals(clauses)
    if pure:
        for lit in pure:
            reduced = _assign(clauses, lit, assign)
            assert reduced is not None  # pure literals cannot empty a clause
            clauses = reduced
        return _dpll_improved(clauses, assign)
    lit = _jw_branch(clauses)
    for choice in (lit, -lit):
        new_assign = dict(assign)
        new = _assign(clauses, choice, new_assign)
        if new is not None:
            r = _dpll_improved(new, new_assign)
            if r is not None:
                return r
    return None


def check_sat(clauses: Clauses, assignment: Assignment) -> bool:
    """True if the assignment satisfies every clause."""
    return all(any(assignment.get(abs(lit), False) == (lit > 0) for lit in c) for c in clauses)


def count_models(clauses: Clauses) -> int:
    """Count satisfying assignments over all variables (#SAT), by DPLL-style splitting.
    Exponential in the worst case."""
    _validate_clauses(clauses)
    n = _num_vars(clauses)

    # Simple and obviously correct: split on variables 1..n in order.
    def split(cls: Clauses, v: int) -> int:
        if any(len(c) == 0 for c in cls):
            return 0
        if v > n:
            return 1
        total = 0
        for choice in (v, -v):
            new = [[lit for lit in c if lit != -choice] for c in cls if choice not in c]
            total += split(new, v + 1)
        return total

    return split([list(c) for c in clauses], 1)


def walksat(clauses: Clauses, max_flips: int = 10000, p: float = 0.5,
            seed: int = 0, restarts: int = 5) -> Assignment | None:
    """WalkSAT local search. INCOMPLETE solver: it returns an assignment or None,
    and None means only "no satisfying assignment was found within the flip
    budget". None does NOT prove the formula is unsatisfiable. When it does
    return an assignment, that assignment is a real satisfying assignment."""
    _validate_clauses(clauses)
    n = _num_vars(clauses)
    rng = random.Random(seed)
    if not clauses:
        return {v: False for v in range(1, n + 1)}
    for _ in range(restarts):
        a = {v: rng.random() < 0.5 for v in range(1, n + 1)}
        for _ in range(max_flips):
            unsat = [c for c in clauses if not any(a[abs(lit)] == (lit > 0) for lit in c)]
            if not unsat:
                return a
            c = rng.choice(unsat)
            if rng.random() < p:
                v = abs(rng.choice(c))
            else:
                def broken(var: int, a: Assignment = a) -> int:
                    a[var] = not a[var]
                    k = sum(1 for cl in clauses if not any(a[abs(lit)] == (lit > 0) for lit in cl))
                    a[var] = not a[var]
                    return k
                v = min((abs(lit) for lit in c), key=broken)
            a[v] = not a[v]
    return None


def random_ksat(n: int, m: int, k: int = 3, seed: int = 0) -> Clauses:
    """Random k-SAT formula with n variables and m clauses (distinct variables per clause)."""
    if n < 1 or m < 0 or k < 1:
        raise ValueError("need n >= 1, m >= 0, k >= 1")
    rng = random.Random(seed)
    k = min(k, n)
    return [[rng.choice([-1, 1]) * v for v in rng.sample(range(1, n + 1), k)] for _ in range(m)]


def parse_dimacs(text: str) -> Clauses:
    """Parse DIMACS CNF text into a list of clauses."""
    clauses: Clauses = []
    cur: list[int] = []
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


def to_dimacs(clauses: Clauses) -> str:
    """Serialize clauses to DIMACS CNF text."""
    _validate_clauses(clauses)
    lines = [f"p cnf {_num_vars(clauses)} {len(clauses)}"]
    lines += [" ".join(map(str, c)) + " 0" for c in clauses]
    return "\n".join(lines) + "\n"
