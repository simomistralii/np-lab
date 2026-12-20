"""Boolean circuits: evaluation, the Tseitin transform, and exact circuit
minimization for small functions.

A P != NP proof would follow from showing that some NP function needs
super-polynomial circuits. Nobody can do that for general circuits: the best
explicit lower bound known is about 3.1n gates (Li and Yang, 2022). This module
lets you compute the *exact* circuit complexity of tiny functions, so you can
see how quickly that question becomes hard even at n = 4.

A circuit here is over the full binary basis B2: every gate computes any of
the 16 Boolean functions of two earlier nodes. Nodes 0..n-1 are the inputs,
gate g is node n+g, and the last gate is the output (a circuit with no gates
outputs an input, given by ``Circuit.output``).

Truth tables are ints: bit t is f on the input whose bits are t (input i is
bit i of t). For example XOR of 2 inputs is 0b0110.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from itertools import combinations

from ..cdcl import cdcl
from ..sat import Clauses

#: names for some of the 16 binary operations, as a 4-bit table op(a, b) = bit (a + 2b)
OPS: dict[str, int] = {
    "and": 0b1000, "or": 0b1110, "xor": 0b0110, "nand": 0b0111,
    "nor": 0b0001, "xnor": 0b1001, "a_and_not_b": 0b0010, "not_a_and_b": 0b0100,
}


def apply_op(op: int, a: int, b: int) -> int:
    """Value of the 4-bit operation table ``op`` on bits a and b."""
    return (op >> (a + 2 * b)) & 1


@dataclass
class Circuit:
    """A circuit over B2. ``gates`` holds (op, left, right) with left, right
    earlier node indices. ``output`` is the output node (default: the last one)."""

    n_inputs: int
    gates: list[tuple[int, int, int]] = field(default_factory=list)
    output: int | None = None

    def __post_init__(self) -> None:
        if self.n_inputs < 1:
            raise ValueError("a circuit needs at least one input")
        for g, (op, a, b) in enumerate(self.gates):
            node = self.n_inputs + g
            if not 0 <= op < 16:
                raise ValueError(f"gate {g}: op must be a 4-bit table, got {op}")
            if not (0 <= a < node and 0 <= b < node):
                raise ValueError(f"gate {g}: inputs must be earlier nodes")

    @property
    def size(self) -> int:
        return len(self.gates)

    @property
    def out(self) -> int:
        if self.output is not None:
            return self.output
        return self.n_inputs + len(self.gates) - 1 if self.gates else 0

    def add(self, op: int | str, a: int, b: int) -> int:
        """Append a gate and return its node index."""
        code = OPS[op] if isinstance(op, str) else op
        self.gates.append((code, a, b))
        self.__post_init__()
        return self.n_inputs + len(self.gates) - 1

    def evaluate(self, bits: Iterable[int]) -> int:
        vals = [int(b) & 1 for b in bits]
        if len(vals) != self.n_inputs:
            raise ValueError(f"expected {self.n_inputs} input bits")
        for op, a, b in self.gates:
            vals.append(apply_op(op, vals[a], vals[b]))
        return vals[self.out]

    def truth_table(self) -> int:
        tt = 0
        for t in range(1 << self.n_inputs):
            if self.evaluate((t >> i) & 1 for i in range(self.n_inputs)):
                tt |= 1 << t
        return tt


def truth_table(f: Callable[..., object], n: int) -> int:
    """Truth table of a Python function of n bits (called as f(x0, ..., x_{n-1}))."""
    tt = 0
    for t in range(1 << n):
        if f(*((t >> i) & 1 for i in range(n))):
            tt |= 1 << t
    return tt


def parity_tt(n: int) -> int:
    return truth_table(lambda *x: sum(x) % 2, n)


def majority_tt(n: int) -> int:
    return truth_table(lambda *x: 2 * sum(x) > n, n)


def and_tt(n: int) -> int:
    return truth_table(lambda *x: all(x), n)


def input_tts(n: int) -> list[int]:
    """Truth tables of the n input projections."""
    return [truth_table(lambda *x, i=i: x[i], n) for i in range(n)]


def to_cnf(circuit: Circuit, output_value: bool = True) -> tuple[Clauses, list[int]]:
    """Tseitin transform: a CNF that is satisfiable iff some input makes the
    circuit output ``output_value``. Variable node+1 holds the value of node, so
    variables 1..n are the inputs. Returns (clauses, input variables).

    This is the step at the heart of Cook-Levin: any polynomial-size circuit
    (for example a verifier) becomes a polynomial-size CNF with one fresh
    variable per gate and at most 8 clauses per gate."""
    clauses: Clauses = []
    n = circuit.n_inputs
    for g, (op, a, b) in enumerate(circuit.gates):
        z, x, y = n + g + 1, a + 1, b + 1
        for va in (0, 1):
            for vb in (0, 1):
                out = apply_op(op, va, vb)
                # (x == va) and (y == vb) -> z == out
                lits = [-x if va else x, -y if vb else y, z if out else -z]
                if x == y:
                    if va != vb:
                        continue  # impossible combination
                    lits = [lits[0], lits[2]]
                clauses.append(lits)
    o = circuit.out + 1
    clauses.append([o if output_value else -o])
    return clauses, list(range(1, n + 1))


# --------------------------------------------------------------------------
# Exact minimization
# --------------------------------------------------------------------------

class _Vars:
    def __init__(self) -> None:
        self.count = 0

    def new(self) -> int:
        self.count += 1
        return self.count


def circuit_sat_encoding(tt: int, n: int, size: int) -> tuple[Clauses, Callable[[dict[int, bool]], Circuit]]:
    """CNF that is satisfiable iff a B2 circuit with exactly ``size`` gates
    computes the truth table ``tt`` on n inputs (n >= 2, size >= 1). Returns the
    clauses and a decoder from a model to the circuit.

    Variables: the value of every gate on every input row, a one-hot choice of
    the two earlier nodes feeding each gate, and the 4-bit table of each gate.
    This is the encoding used in exact synthesis (Kojevnikov, Kulikov and
    Yaroslavtsev 2009; Knuth, TAOCP 7.1.2)."""
    if n < 2:
        raise ValueError("n must be >= 2")
    if size < 1:
        raise ValueError("size must be >= 1")
    rows = 1 << n
    V = _Vars()
    val: dict[tuple[int, int], int] = {}
    for i in range(n, n + size):
        for t in range(rows):
            val[i, t] = V.new()
    op: dict[tuple[int, int, int], int] = {}
    for i in range(n, n + size):
        for a in (0, 1):
            for b in (0, 1):
                op[i, a, b] = V.new()
    sel: dict[int, dict[tuple[int, int], int]] = {}
    for i in range(n, n + size):
        sel[i] = {(j, k): V.new() for j, k in combinations(range(i), 2)}

    def node_lit(node: int, t: int, want: int) -> int | bool:
        """Literal meaning 'node has value want on row t', or a constant."""
        if node < n:
            return ((t >> node) & 1) == want
        v = val[node, t]
        return v if want else -v

    clauses: Clauses = []
    for i in range(n, n + size):
        choices = list(sel[i].values())
        clauses.append(choices)
        for c1, c2 in combinations(choices, 2):
            clauses.append([-c1, -c2])
        for (j, k), s in sel[i].items():
            for t in range(rows):
                for a in (0, 1):
                    for b in (0, 1):
                        for c in (0, 1):
                            # s and val_j=a and val_k=b and val_i=c -> op_i(a,b)=c
                            clause: list[int] = [-s]
                            skip = False
                            for node, want in ((j, a), (k, b), (i, c)):
                                lit = node_lit(node, t, want)
                                if lit is True:
                                    continue
                                if lit is False:
                                    skip = True
                                    break
                                clause.append(-lit)
                            if skip:
                                continue
                            o = op[i, a, b]
                            clause.append(o if c else -o)
                            clauses.append(clause)
    last = n + size - 1
    for t in range(rows):
        v = val[last, t]
        clauses.append([v] if (tt >> t) & 1 else [-v])

    def decode(model: dict[int, bool]) -> Circuit:
        circ = Circuit(n)
        for i in range(n, n + size):
            (j, k), = [jk for jk, s in sel[i].items() if model.get(s)]
            code = sum(1 << (a + 2 * b) for a in (0, 1) for b in (0, 1) if model.get(op[i, a, b]))
            circ.add(code, j, k)
        return circ

    return clauses, decode


def find_circuit(tt: int, n: int, size: int) -> Circuit | None:
    """A B2 circuit with exactly ``size`` gates computing tt, or None if there is none.
    Uses np-lab's own CDCL solver on :func:`circuit_sat_encoding`."""
    if size == 0:
        return Circuit(n, output=input_tts(n).index(tt)) if tt in input_tts(n) else None
    clauses, decode = circuit_sat_encoding(tt, n, size)
    model = cdcl(clauses)
    if model is None:
        return None
    assert isinstance(model, dict)
    circ = decode(model)
    if circ.truth_table() != tt:  # pragma: no cover - would be a solver bug
        raise AssertionError("decoded circuit does not compute the target")
    return circ


@dataclass
class MinimizationResult:
    truth_table: int
    n: int
    size: int | None  # exact circuit complexity, or None if above max_size
    circuit: Circuit | None
    proven_lower: int  # every size below this was refuted by the SAT solver


def minimize(tt: int, n: int, max_size: int = 6) -> MinimizationResult:
    """Exact B2 circuit complexity of tt, by asking the SAT solver for size 0, 1,
    2, ... in turn. Each "no" is a proof (an UNSAT verdict from a complete solver)
    that no smaller circuit exists."""
    if not 0 <= tt < (1 << (1 << n)):
        raise ValueError("truth table out of range")
    for s in range(max_size + 1):
        circ = find_circuit(tt, n, s)
        if circ is not None:
            return MinimizationResult(tt, n, s, circ, s)
    return MinimizationResult(tt, n, None, None, max_size + 1)


def all_complexities(n: int, max_size: int) -> dict[int, int]:
    """Exact B2 complexity of every n-input function with complexity <= max_size,
    by breadth-first search over sets of computed signals (independent of the
    SAT encoding, so the two cross-check each other). Functions missing from the
    result need more than max_size gates."""
    rows = 1 << n
    full = (1 << rows) - 1
    best: dict[int, int] = {t: 0 for t in input_tts(n)}
    frontier = {frozenset(input_tts(n))}

    def gate(op: int, x: int, y: int) -> int:
        out = 0
        for a in (0, 1):
            for b in (0, 1):
                if (op >> (a + 2 * b)) & 1:
                    out |= (x if a else full & ~x) & (y if b else full & ~y)
        return out

    for depth in range(1, max_size + 1):
        nxt: set[frozenset[int]] = set()
        for signals in frontier:
            sig = sorted(signals)
            for x, y in combinations(sig, 2):
                for op in range(16):
                    g = gate(op, x, y)
                    if g not in best:
                        best[g] = depth
                    if g not in signals and depth < max_size:
                        nxt.add(signals | {g})
        frontier = nxt
    return best


def shannon_lower_bound(n: int) -> int:
    """A size s such that some n-input function needs at least s gates, by
    counting. Circuits with s gates, with any node as the output, number at most
    (n + s) * prod over gates of 16 * C(nodes before it, 2), and there are
    2^(2^n) functions: while that count is below 2^(2^n), some function is left
    over. Shannon (1949): almost every function needs about 2^n / n gates, yet
    no explicit function in NP is known to need even 3.1n."""
    target = 1 << (1 << n)
    s = 0
    while True:
        count = n + s
        for g in range(s):
            m = n + g
            count *= 16 * (m * (m - 1) // 2)
        if count >= target:
            return s
        s += 1
