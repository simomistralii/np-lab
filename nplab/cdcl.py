"""A conflict-driven clause learning (CDCL) SAT solver in pure Python.

Features: two-watched-literal unit propagation, first-UIP conflict analysis
with local clause minimization, non-chronological backjumping, VSIDS-style
variable activity with decay, phase saving, Luby restarts, and learned-clause
deletion ranked by literal block distance (LBD).

It is complete: ``None`` is returned exactly when the formula is
unsatisfiable, and the clause database stays bounded by deletion. Worst-case
running time is still exponential (resolution lower bounds such as the
pigeonhole principle apply to it), and pure Python is far slower than
compiled solvers, so this is for study and small instances.
"""
from __future__ import annotations

import heapq

from .sat import Assignment, Clauses, _num_vars, _validate_clauses

_RESTART_UNIT = 64  # conflicts in the first Luby interval
_REDUCE_FIRST = 600  # learned-clause budget before the first reduction
_REDUCE_STEP = 300  # budget growth after each reduction
_DECAY = 0.95


def _luby(i: int) -> int:
    """The i-th (1-based) term of the Luby sequence 1,1,2,1,1,2,4,..."""
    k = 1
    while (1 << k) - 1 < i:
        k += 1
    while True:
        if (1 << k) - 1 == i:
            return 1 << (k - 1)
        i -= (1 << (k - 1)) - 1
        k = 1
        while (1 << k) - 1 < i:
            k += 1


def cdcl(
    clauses: Clauses, return_stats: bool = False
) -> Assignment | tuple[Assignment | None, dict[str, int]] | None:
    """Solve a CNF formula. Returns a full assignment {var: bool} or None (UNSAT).

    With ``return_stats=True`` returns ``(result, stats)`` where stats counts
    ``conflicts``, ``decisions``, ``learned`` clauses, ``restarts`` and
    ``deleted`` learned clauses.
    """
    _validate_clauses(clauses)
    n = _num_vars(clauses)
    stats = {"conflicts": 0, "decisions": 0, "learned": 0, "restarts": 0, "deleted": 0}

    def finish(res: Assignment | None):
        return (res, stats) if return_stats else res

    # lv[lit + n]: 1 true, -1 false, 0 unassigned
    lv = [0] * (2 * n + 1)
    level = [0] * (n + 1)
    reason: list[int | None] = [None] * (n + 1)
    trail: list[int] = []
    trail_lim: list[int] = []
    watches: dict[int, list[int]] = {}
    for v in range(1, n + 1):
        watches[v] = []
        watches[-v] = []

    db: list[list[int]] = []
    learnt_flag: list[bool] = []
    lbd_of: list[int] = []
    deleted: list[bool] = []
    units: list[int] = []

    for c in clauses:
        lits = list(dict.fromkeys(c))  # drop duplicate literals
        if any(-x in lits for x in lits):
            continue  # tautology
        if not lits:
            return finish(None)
        if len(lits) == 1:
            units.append(lits[0])
            continue
        ci = len(db)
        db.append(lits)
        learnt_flag.append(False)
        lbd_of.append(0)
        deleted.append(False)
        watches[lits[0]].append(ci)
        watches[lits[1]].append(ci)

    def enqueue(lit: int, why: int | None) -> bool:
        s = lv[lit + n]
        if s != 0:
            return s > 0
        lv[lit + n] = 1
        lv[-lit + n] = -1
        v = abs(lit)
        level[v] = len(trail_lim)
        reason[v] = why
        trail.append(lit)
        return True

    qhead = 0

    def propagate() -> int | None:
        """Two-watched-literal propagation. Returns a conflicting clause index or None."""
        nonlocal qhead
        while qhead < len(trail):
            p = trail[qhead]
            qhead += 1
            fl = -p
            ws = watches[fl]
            i = j = 0
            m = len(ws)
            while i < m:
                ci = ws[i]
                i += 1
                c = db[ci]
                if c[0] == fl:
                    c[0], c[1] = c[1], c[0]
                first = lv[c[0] + n]
                if first > 0:
                    ws[j] = ci
                    j += 1
                    continue
                for k in range(2, len(c)):
                    if lv[c[k] + n] >= 0:
                        c[1], c[k] = c[k], c[1]
                        watches[c[1]].append(ci)
                        break
                else:
                    ws[j] = ci
                    j += 1
                    if first < 0:  # all literals false: conflict
                        while i < m:
                            ws[j] = ws[i]
                            j += 1
                            i += 1
                        del ws[j:]
                        qhead = len(trail)
                        return ci
                    enqueue(c[0], ci)
            del ws[j:]
        return None

    activity = [0.0] * (n + 1)
    phase = [False] * (n + 1)
    inc = 1.0
    heap: list[tuple[float, int]] = [(0.0, v) for v in range(1, n + 1)]
    heapq.heapify(heap)

    def bump(v: int) -> None:
        nonlocal inc, heap
        activity[v] += inc
        if activity[v] > 1e100:
            for u in range(1, n + 1):
                activity[u] *= 1e-100
            inc *= 1e-100
            heap = [(-activity[u], u) for u in range(1, n + 1) if lv[u + n] == 0]
            heapq.heapify(heap)
        elif lv[v + n] == 0:
            heapq.heappush(heap, (-activity[v], v))

    def analyze(confl: int) -> tuple[list[int], int, int]:
        """First-UIP learning. Returns (learned clause, backjump level, LBD)."""
        seen = [False] * (n + 1)
        learnt: list[int] = [0]
        counter = 0
        cur = len(trail_lim)
        clause = db[confl]
        idx = len(trail) - 1
        p = 0
        while True:
            for lit in clause:
                v = abs(lit)
                if v == abs(p) or seen[v] or level[v] == 0:
                    continue
                seen[v] = True
                bump(v)
                if level[v] == cur:
                    counter += 1
                else:
                    learnt.append(lit)
            while not seen[abs(trail[idx])]:
                idx -= 1
            p = trail[idx]
            idx -= 1
            counter -= 1
            if counter == 0:
                break
            why = reason[abs(p)]
            assert why is not None
            clause = db[why]
        learnt[0] = -p
        # local minimization: drop a literal whose reason is covered by the clause
        kept = [learnt[0]]
        for lit in learnt[1:]:
            v = abs(lit)
            r = reason[v]
            if r is None:
                kept.append(lit)
                continue
            if all(abs(q) == v or seen[abs(q)] or level[abs(q)] == 0 for q in db[r]):
                continue
            kept.append(lit)
        learnt = kept
        lbd = len({level[abs(x)] for x in learnt})
        if len(learnt) == 1:
            return learnt, 0, 1
        best = max(range(1, len(learnt)), key=lambda i: level[abs(learnt[i])])
        learnt[1], learnt[best] = learnt[best], learnt[1]
        return learnt, level[abs(learnt[1])], lbd

    def backjump(lvl: int) -> None:
        nonlocal qhead
        if len(trail_lim) <= lvl:
            return
        start = trail_lim[lvl]
        for lit in trail[start:]:
            v = abs(lit)
            phase[v] = lit > 0
            lv[lit + n] = 0
            lv[-lit + n] = 0
            reason[v] = None
            heapq.heappush(heap, (-activity[v], v))
        del trail[start:]
        del trail_lim[lvl:]
        qhead = len(trail)

    def reduce_db() -> None:
        """Delete the worse half of learned clauses. Only called at level 0,
        where no kept literal depends on a clause reason."""
        cand = [
            ci for ci in range(len(db))
            if learnt_flag[ci] and not deleted[ci] and lbd_of[ci] > 2 and len(db[ci]) > 2
        ]
        cand.sort(key=lambda ci: (lbd_of[ci], len(db[ci])))
        for ci in cand[len(cand) // 2:]:
            deleted[ci] = True
            stats["deleted"] += 1
        for lit, ws in watches.items():
            watches[lit] = [ci for ci in ws if not deleted[ci]]

    for u in units:
        if not enqueue(u, None):
            return finish(None)
    if propagate() is not None:
        return finish(None)

    restart_i = 1
    next_restart = _RESTART_UNIT * _luby(restart_i)
    since_restart = 0
    budget = _REDUCE_FIRST

    while True:
        confl = propagate()
        if confl is not None:
            stats["conflicts"] += 1
            since_restart += 1
            if not trail_lim:
                return finish(None)
            learnt, back, lbd = analyze(confl)
            backjump(back)
            inc /= _DECAY
            if len(learnt) == 1:
                enqueue(learnt[0], None)
            else:
                ci = len(db)
                db.append(learnt)
                learnt_flag.append(True)
                lbd_of.append(lbd)
                deleted.append(False)
                watches[learnt[0]].append(ci)
                watches[learnt[1]].append(ci)
                enqueue(learnt[0], ci)
                stats["learned"] += 1
            continue
        if since_restart >= next_restart:
            stats["restarts"] += 1
            backjump(0)
            since_restart = 0
            restart_i += 1
            next_restart = _RESTART_UNIT * _luby(restart_i)
            if stats["learned"] - stats["deleted"] > budget:
                reduce_db()
                budget += _REDUCE_STEP
            continue
        v = 0
        while heap:
            negact, u = heapq.heappop(heap)
            if lv[u + n] == 0 and -negact == activity[u]:
                v = u
                break
        if v == 0:
            return finish({u: lv[u + n] > 0 for u in range(1, n + 1)})
        stats["decisions"] += 1
        trail_lim.append(len(trail))
        enqueue(v if phase[v] else -v, None)
