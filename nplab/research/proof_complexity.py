"""Resolution: proof checking, width-bounded search and tree-like refutations.

Proof complexity is the other road to P vs NP: NP = coNP would need short
proofs of every unsatisfiable formula in *some* proof system (Cook and
Reckhow, 1979), and P = NP implies NP = coNP. Proving that every proof
system has formulas without short proofs would separate P from NP. For
resolution, the system behind DPLL and CDCL, exponential lower bounds are
known (Haken 1985 for the pigeonhole principle, Urquhart 1987 for Tseitin
formulas), and this module lets you watch them happen on small instances.

A proof is a list of steps. Each step is either ``("axiom", i)``, which
copies clause i of the formula, or ``("resolve", p, q, v)``, which resolves
earlier steps p and q on variable v (p must contain v and q must contain -v).
A refutation is a proof whose last step is the empty clause.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import combinations

from ..sat import Clauses

Step = tuple  # ("axiom", i) or ("resolve", p, q, v)


def _norm(clause: Sequence[int]) -> frozenset[int]:
    return frozenset(clause)


def check_refutation(clauses: Clauses, proof: list[Step]) -> list[frozenset[int]]:
    """Check a resolution proof step by step and return the derived clauses.
    Raises ValueError naming the first wrong step, or if the proof does not end
    with the empty clause."""
    derived: list[frozenset[int]] = []
    for idx, step in enumerate(proof):
        if not step:
            raise ValueError(f"step {idx}: empty step")
        if step[0] == "axiom":
            if len(step) != 2 or not 0 <= step[1] < len(clauses):
                raise ValueError(f"step {idx}: bad axiom reference {step!r}")
            derived.append(_norm(clauses[step[1]]))
        elif step[0] == "resolve":
            if len(step) != 4:
                raise ValueError(f"step {idx}: resolve needs (p, q, var)")
            _, p, q, v = step
            if not (0 <= p < idx and 0 <= q < idx):
                raise ValueError(f"step {idx}: premises must be earlier steps")
            if v <= 0:
                raise ValueError(f"step {idx}: resolve on a positive variable number")
            cp, cq = derived[p], derived[q]
            if v not in cp or -v not in cq:
                raise ValueError(f"step {idx}: step {p} must contain {v} and step {q} must contain {-v}")
            derived.append((cp - {v}) | (cq - {-v}))
        else:
            raise ValueError(f"step {idx}: unknown rule {step[0]!r}")
    if not derived or derived[-1]:
        raise ValueError("the proof does not end with the empty clause")
    return derived


def proof_width(clauses: Clauses, proof: list[Step]) -> int:
    """Largest clause derived by a resolution step (axioms not counted)."""
    derived = check_refutation(clauses, proof)
    widths = [len(c) for c, s in zip(derived, proof) if s[0] == "resolve"]
    return max(widths, default=0)


def refute_bounded_width(clauses: Clauses, width: int, max_clauses: int = 40_000,
                         max_resolutions: int = 2_000_000) -> list[Step] | None:
    """Search for a resolution refutation in which every derived clause has at
    most ``width`` literals, by saturation. Returns a checked proof, or None
    when the width-``width`` closure contains no empty clause (so no such
    refutation exists). Raises RuntimeError past ``max_clauses`` clauses.

    The closure has at most (2n+1)^width clauses, so this is polynomial for a
    fixed width: Ben-Sasson and Wigderson (2001) showed that short proofs can
    be made narrow, so a formula with no narrow refutation has no short one."""
    steps: list[Step] = []
    index: dict[frozenset[int], int] = {}
    by_lit: dict[int, list[frozenset[int]]] = {}
    work: list[frozenset[int]] = []

    def add(cl: frozenset[int], step: Step) -> None:
        index[cl] = len(steps)
        steps.append(step)
        work.append(cl)
        for x in cl:
            by_lit.setdefault(x, []).append(cl)

    for i, c in enumerate(clauses):
        cl = _norm(c)
        if any(-lit in cl for lit in cl) or cl in index:
            continue
        add(cl, ("axiom", i))
        if not cl:
            return steps
    pos = 0
    tried = 0
    while pos < len(work):
        cur = work[pos]
        pos += 1
        for lit in cur:
            tried += len(by_lit.get(-lit, ()))
            if tried > max_resolutions:
                raise RuntimeError(
                    f"gave up after {max_resolutions} resolution attempts at width {width}")
            for d in list(by_lit.get(-lit, ())):
                res = (cur - {lit}) | (d - {-lit})
                if len(res) > width or res in index or any(-x in res for x in res):
                    continue
                p, q = (index[cur], index[d]) if lit > 0 else (index[d], index[cur])
                add(res, ("resolve", p, q, abs(lit)))
                if not res:
                    return _prune(steps)
                if len(index) > max_clauses:
                    raise RuntimeError(
                        f"the width-{width} closure passed {max_clauses} clauses")
    return None


def _prune(steps: list[Step]) -> list[Step]:
    """Keep only the steps the final empty clause depends on, renumbered."""
    need = {len(steps) - 1}
    for i in range(len(steps) - 1, -1, -1):
        if i in need and steps[i][0] == "resolve":
            need.add(steps[i][1])
            need.add(steps[i][2])
    order = sorted(need)
    new_index = {old: new for new, old in enumerate(order)}
    out: list[Step] = []
    for old in order:
        s = steps[old]
        if s[0] == "axiom":
            out.append(s)
        else:
            out.append(("resolve", new_index[s[1]], new_index[s[2]], s[3]))
    return out


def min_refutation_width(clauses: Clauses, max_width: int = 8,
                         max_clauses: int = 40_000,
                         max_resolutions: int = 2_000_000) -> int | None:
    """Smallest w such that a resolution refutation with derived clauses of
    width <= w exists, or None if none exists up to max_width (for example
    because the formula is satisfiable).

    Raises RuntimeError when a width needs more than ``max_clauses`` clauses or
    ``max_resolutions`` resolution attempts to settle, which happens quickly:
    the closure can hold (2n)^w clauses."""
    for w in range(0, max_width + 1):
        if refute_bounded_width(clauses, w, max_clauses, max_resolutions) is not None:
            return w
    return None


@dataclass
class TreeRefutation:
    proof: list[Step]
    leaves: int

    @property
    def size(self) -> int:
        return len(self.proof)


def treelike_refutation(clauses: Clauses, max_leaves: int = 1_000_000) -> TreeRefutation | None:
    """A tree-like resolution refutation built from a DPLL search tree with no
    learning, or None if the formula is satisfiable.

    Branching follows the falsified-clause-first rule: branch on a literal of a
    shortest clause not yet satisfied. At a leaf a clause is falsified; each
    inner node resolves its two children's clauses on the branching variable.
    Tree-like resolution and DPLL without learning are polynomially equivalent,
    so the size of this tree is an upper bound on the tree-like resolution size
    and grows exponentially on pigeonhole and Tseitin formulas."""
    cls = [_norm(c) for c in clauses]
    steps: list[Step] = []
    leaves = 0
    axiom_step: dict[int, int] = {}

    def axiom(i: int) -> int:
        if i not in axiom_step:
            axiom_step[i] = len(steps)
            steps.append(("axiom", i))
        return axiom_step[i]

    def falsified(assign: dict[int, bool]) -> int | None:
        for i, c in enumerate(cls):
            if all(assign.get(abs(x)) is not None and assign[abs(x)] != (x > 0) for x in c):
                return i
        return None

    def pick(assign: dict[int, bool]) -> int | None:
        best = None
        best_len = 0
        for c in cls:
            if any(assign.get(abs(x)) == (x > 0) for x in c):
                continue
            free = [x for x in c if abs(x) not in assign]
            if free and (best is None or len(free) < best_len):
                best, best_len = free[0], len(free)
        return best

    def solve(assign: dict[int, bool]) -> tuple[int, frozenset[int]] | None:
        """Returns (step index, clause) of a clause falsified by assign, or None if SAT."""
        nonlocal leaves
        i = falsified(assign)
        if i is not None:
            leaves += 1
            if leaves > max_leaves:
                raise RuntimeError("search tree too large")
            return axiom(i), cls[i]
        lit = pick(assign)
        if lit is None:
            return None  # every clause satisfied
        v = abs(lit)
        results = []
        for value in (lit > 0, lit < 0):
            assign[v] = value
            r = solve(assign)
            del assign[v]
            if r is None:
                return None
            results.append((value, r))
        (va, (sa, ca)), (_, (sb, cb)) = results
        # ca is falsified with v = va, cb with v = not va
        pos_side, neg_side = ((sb, cb), (sa, ca)) if va else ((sa, ca), (sb, cb))
        # pos_side was falsified with v False, so it may contain v; neg_side may contain -v
        if v not in pos_side[1]:
            return pos_side
        if -v not in neg_side[1]:
            return neg_side
        steps.append(("resolve", pos_side[0], neg_side[0], v))
        return len(steps) - 1, (pos_side[1] - {v}) | (neg_side[1] - {-v})

    r = solve({})
    if r is None:
        return None
    proof = _prune(steps[: r[0] + 1]) if steps[r[0]][0] == "resolve" or r[1] == frozenset() else None
    if proof is None:  # pragma: no cover - the root clause is always empty for UNSAT input
        raise AssertionError("root clause is not empty")
    check_refutation(clauses, proof)
    return TreeRefutation(proof, leaves)


def resolve_pairs(clauses: Clauses) -> int:
    """Number of clashing clause pairs (a quick measure of how much one
    round of resolution can produce)."""
    cls = [_norm(c) for c in clauses]
    return sum(1 for a, b in combinations(cls, 2) if any(-x in b for x in a))
