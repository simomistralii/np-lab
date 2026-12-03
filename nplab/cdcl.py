"""A small conflict-driven clause learning (CDCL) SAT solver.

This is a teaching-sized CDCL: unit propagation, first-UIP conflict analysis,
non-chronological backjumping, a VSIDS-like activity heuristic and phase saving.
It has no restarts and no clause deletion, so it is not competitive with real
solvers. It is complete: ``None`` is returned exactly when the formula is
unsatisfiable. Worst-case running time is still exponential.
"""
from __future__ import annotations

from .sat import Assignment, Clauses, _num_vars, _validate_clauses


def cdcl(clauses: Clauses, return_stats: bool = False) -> Assignment | tuple[Assignment | None, dict[str, int]] | None:
    """Solve a CNF formula. Returns a full assignment {var: bool} or None (UNSAT).

    With ``return_stats=True`` returns ``(result, stats)`` where stats counts
    ``conflicts``, ``decisions`` and ``learned`` clauses.
    """
    _validate_clauses(clauses)
    n = _num_vars(clauses)
    stats = {"conflicts": 0, "decisions": 0, "learned": 0}

    def finish(res: Assignment | None):
        return (res, stats) if return_stats else res

    db: list[list[int]] = []
    for c in clauses:
        lits = list(dict.fromkeys(c))  # drop duplicate literals
        if any(-x in lits for x in lits):
            continue  # tautology
        if not lits:
            return finish(None)
        db.append(lits)

    value: dict[int, bool] = {}  # var -> value
    level: dict[int, int] = {}
    reason: dict[int, int | None] = {}
    trail: list[int] = []
    trail_lim: list[int] = []
    activity = {v: 0.0 for v in range(1, n + 1)}
    phase = {v: False for v in range(1, n + 1)}
    bump = 1.0

    def lit_val(lit: int) -> bool | None:
        v = value.get(abs(lit))
        return None if v is None else (v == (lit > 0))

    def enqueue(lit: int, why: int | None) -> None:
        value[abs(lit)] = lit > 0
        level[abs(lit)] = len(trail_lim)
        reason[abs(lit)] = why
        trail.append(lit)

    def propagate() -> int | None:
        """Unit propagate to fixpoint. Returns a conflicting clause index or None."""
        changed = True
        while changed:
            changed = False
            for ci, c in enumerate(db):
                unassigned = None
                n_un = 0
                satisfied = False
                for lit in c:
                    lv = lit_val(lit)
                    if lv is True:
                        satisfied = True
                        break
                    if lv is None:
                        n_un += 1
                        unassigned = lit
                if satisfied:
                    continue
                if n_un == 0:
                    return ci
                if n_un == 1 and unassigned is not None:
                    enqueue(unassigned, ci)
                    changed = True
        return None

    def analyze(confl: int) -> tuple[list[int], int]:
        """First-UIP learning. Returns (learned clause, backjump level)."""
        nonlocal bump
        seen: set[int] = set()
        learnt: list[int] = []
        counter = 0
        cur = len(trail_lim)
        clause = db[confl]
        idx = len(trail) - 1
        p = 0
        while True:
            for lit in clause:
                v = abs(lit)
                if v == abs(p) or v in seen or level[v] == 0:
                    continue
                seen.add(v)
                activity[v] += bump
                if level[v] == cur:
                    counter += 1
                else:
                    learnt.append(lit)
            while abs(trail[idx]) not in seen:
                idx -= 1
            p = trail[idx]
            idx -= 1
            counter -= 1
            if counter == 0:
                break
            why = reason[abs(p)]
            assert why is not None
            clause = db[why]
        learnt.insert(0, -p)
        bump *= 1.05
        if len(learnt) == 1:
            return learnt, 0
        # put the literal with the highest remaining level second
        best = max(range(1, len(learnt)), key=lambda i: level[abs(learnt[i])])
        learnt[1], learnt[best] = learnt[best], learnt[1]
        return learnt, level[abs(learnt[1])]

    def backjump(lvl: int) -> None:
        while len(trail_lim) > lvl:
            start = trail_lim.pop()
            while len(trail) > start:
                lit = trail.pop()
                v = abs(lit)
                phase[v] = lit > 0
                del value[v], level[v], reason[v]

    while True:
        confl = propagate()
        if confl is not None:
            stats["conflicts"] += 1
            if not trail_lim:
                return finish(None)
            learnt, back = analyze(confl)
            backjump(back)
            db.append(learnt)
            stats["learned"] += 1
            enqueue(learnt[0], len(db) - 1)
            continue
        free = [v for v in range(1, n + 1) if v not in value]
        if not free:
            model = {v: value[v] for v in range(1, n + 1)}
            return finish(model)
        v = max(free, key=lambda x: (activity[x], -x))
        stats["decisions"] += 1
        trail_lim.append(len(trail))
        enqueue(v if phase[v] else -v, None)
