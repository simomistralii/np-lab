"""Command line: python -m nplab {sat,tsp,subset-sum,knapsack,vertex-cover,
independent-set,clique,coloring,hamiltonian,set-cover,reductions} ..."""
import argparse
import json
import sys
import time
from collections.abc import Callable

from . import (
    __version__,
    check_sat,
    chromatic_number,
    dpll,
    graph_coloring,
    hamiltonian_cycle,
    is_valid_knapsack,
    knapsack_brute_force,
    knapsack_dp,
    knapsack_greedy,
    max_clique,
    max_independent_set,
    parse_dimacs,
    random_euclidean,
    read_tsplib,
    sat3_to_independent_set,
    set_cover_brute_force,
    set_cover_greedy,
    subset_sum_dp,
    subset_sum_meet_in_middle,
    tsp_brute_force,
    tsp_held_karp,
    tsp_nearest_neighbor,
    tsp_two_opt,
    vertex_cover_brute_force,
    walksat,
)
from .tsp import Matrix, Tour

GRAPH_HELP = 'edges as "0-1,1-2,2-0"; omit for the empty graph'
TSP_SOLVERS: dict[str, Callable[[Matrix], tuple[float, Tour]]] = {
    "held-karp": tsp_held_karp,
    "nearest-neighbor": tsp_nearest_neighbor,
    "two-opt": tsp_two_opt,
    "brute-force": tsp_brute_force,
}
TSP_EXACT_LIMITS = {"held-karp": 15, "brute-force": 10}
#: np-lab's own solvers as candidates. "cdcl" reports deterministic work
#: (decisions plus conflicts), so its numbers are the same on every machine;
#: the other two are timed.
RESEARCH_SOLVERS: dict[str, str] = {"cdcl": "cdcl_candidate", "dpll": "dpll", "walksat": "walksat"}
#: filled lazily in _research_functions() so importing the CLI stays cheap
RESEARCH_FUNCTIONS: dict[str, str] = {
    "parity": "parity_tt",
    "majority": "majority_tt",
    "and": "and_tt",
}


def _parse_edges(text):
    """Parse "0-1,1-2" into [(0, 1), (1, 2)]."""
    edges = []
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        u, sep, v = part.partition("-")
        if not sep:
            raise ValueError(f"bad edge {part!r}: expected U-V, for example 0-1")
        try:
            edges.append((int(u), int(v)))
        except ValueError:
            raise ValueError(f"bad edge {part!r}: vertices must be integers") from None
    return edges


def _parse_items(pairs):
    """Parse "5:10" into (weight 5, value 10)."""
    items = []
    for part in pairs:
        w, sep, v = part.partition(":")
        if not sep:
            raise ValueError(f"bad item {part!r}: expected WEIGHT:VALUE, for example 5:10")
        try:
            items.append((int(w), int(v)))
        except ValueError:
            raise ValueError(f"bad item {part!r}: weight and value must be integers") from None
    return items


def _parse_subsets(specs):
    """Parse ["0,1", "1,2"] into [[0, 1], [1, 2]]."""
    subsets = []
    for spec in specs:
        try:
            subsets.append([int(x) for x in spec.split(",") if x.strip()])
        except ValueError:
            raise ValueError(f"bad subset {spec!r}: expected comma-separated integers") from None
    return subsets


def _emit(a, solver, answer, objective=None, *, status=None, heuristic=False):
    data = {
        "problem": a.cmd,
        "status": status or ("found" if answer is not None else "not found"),
        "solver": solver,
        "answer": answer,
        "objective": objective,
        "elapsed_s": time.perf_counter() - a.started,
    }
    if heuristic:
        data["evidence"] = "heuristic; no optimality claim"
    print(json.dumps(data, allow_nan=False))


def _knapsack(a):
    items = _parse_items(a.items)
    if a.capacity <= 100_000:
        solver, name = knapsack_dp, "knapsack_dp, exact"
    elif len(items) <= 20:
        solver, name = knapsack_brute_force, "knapsack_brute_force, exact"
    else:
        solver, name = knapsack_greedy, "knapsack_greedy, heuristic (at least half of the optimum)"
    value, chosen = solver(items, a.capacity)
    assert is_valid_knapsack(items, a.capacity, chosen)
    weight = sum(items[i][0] for i in chosen)
    if a.json:
        _emit(a, solver.__name__, chosen, value, status="found" if chosen else "not found",
              heuristic=solver is knapsack_greedy)
        return 0 if chosen else 1
    print(f"best value: {value}  ({name})")
    print(f"weight: {weight} of capacity {a.capacity}")
    if not chosen:
        print("no item fits the capacity")
        return 1
    print("chosen (0-based indices): " + ", ".join(map(str, chosen)))
    print("chosen (weight:value): " + ", ".join(f"{items[i][0]}:{items[i][1]}" for i in chosen))
    return 0


def _graph_problem(a):
    n, edges = a.n, _parse_edges(a.edges)
    if a.cmd == "vertex-cover":
        solution = vertex_cover_brute_force(n, edges)
        label = "minimum vertex cover"
        ok = a.k is None or (solution is not None and len(solution) <= a.k)
        demand = f"vertex cover of size <= {a.k}"
    elif a.cmd == "independent-set":
        solution = max_independent_set(n, edges)
        label = "maximum independent set"
        ok = a.k is None or len(solution) >= a.k
        demand = f"independent set of size >= {a.k}"
    else:
        solution = max_clique(n, edges)
        label = "maximum clique"
        ok = a.k is None or len(solution) >= a.k
        demand = f"clique of size >= {a.k}"
    if a.json:
        found = solution is not None and ok
        _emit(a, label, solution if found else None, len(solution) if solution is not None else None)
        return 0 if found else 1
    if solution is None:
        print(f"no {label}")
        return 1
    if not ok:
        print(f"no {demand}: the {label} is {solution} (size {len(solution)})")
        return 1
    print(f"{label}: {solution} (size {len(solution)})")
    return 0


def _coloring(a):
    n, edges = a.n, _parse_edges(a.edges)
    k = chromatic_number(n, edges) if a.k is None else a.k
    colors = graph_coloring(n, edges, k)
    if a.json:
        _emit(a, "graph_coloring", colors, k if colors is not None else None)
        return 0 if colors is not None else 1
    if colors is None:
        print(f"no {k}-coloring")
        return 1
    print(f"{k}-coloring: {colors}")
    return 0


def _hamiltonian(a):
    n, edges = a.n, _parse_edges(a.edges)
    cycle = hamiltonian_cycle(n, edges)
    if a.json:
        _emit(a, "hamiltonian_cycle", cycle)
        return 0 if cycle is not None else 1
    if cycle is None:
        print("no Hamiltonian cycle")
        return 1
    print("Hamiltonian cycle: " + "-".join(map(str, cycle)))
    return 0


def _set_cover(a):
    subsets = _parse_subsets(a.subset)
    solver = set_cover_brute_force if len(subsets) <= 20 else set_cover_greedy
    chosen = solver(a.universe, subsets)
    if a.json:
        _emit(a, solver.__name__, chosen, len(chosen) if chosen is not None else None,
              heuristic=solver is set_cover_greedy)
        return 0 if chosen is not None else 1
    if chosen is None:
        print("no cover")
        return 1
    print(f"cover: {chosen} ({len(chosen)} of {len(subsets)} subsets)")
    return 0


def _reduction(a):
    with open(a.file) as f:
        clauses = parse_dimacs(f.read())
    n, edges, k = sat3_to_independent_set(clauses)
    if a.json:
        _emit(a, "sat3_to_independent_set", {"n": n, "edges": edges, "k": k})
        return 0
    print(f"3-SAT to independent set: {n} vertices, k = {k}")
    print("edges: " + (", ".join(f"{u}-{v}" for u, v in edges) or "none"))
    return 0


def _research(a) -> int:
    """nplab research {families,reproduce,attack,minimize,refute,barriers}"""
    from .research import (
        FAMILIES,
        barriers,
        circuits,
        generate,
        min_refutation_width,
        minimize,
        reproduce,
        treelike_refutation,
    )
    from .research import attack as run_attack

    if a.research == "families":
        rows = [
            {"family": f.name, "sizes": list(f.sizes), "size_unit": f.size_label,
             "description": f.description}
            for f in FAMILIES.values()
        ]
        if a.json:
            _emit(a, "families", rows)
            return 0
        for f in FAMILIES.values():
            print(f"{f.name:<14} {f.description}")
            print(f"{'':<14} sizes ({f.size_label}): {', '.join(str(s) for s in f.sizes)}")
        return 0

    if a.research == "reproduce":
        instance = generate(a.family, a.size, a.seed)
        text = reproduce(a.family, a.size, a.seed)
        if a.json:
            _emit(a, "reproduce", {"dimacs": text, "expected": instance.expected,
                                   "note": instance.note})
            return 0
        answer = {True: "SAT", False: "UNSAT", None: "unknown"}[instance.expected]
        print(f"c {instance.family} size {instance.size} seed {instance.seed}: {instance.note}")
        print(f"c known answer: {answer}")
        print(text, end="")
        return 0

    if a.research == "attack":
        from . import research as research_pkg
        solver = getattr(research_pkg, RESEARCH_SOLVERS[a.solver], None) or globals()[a.solver]
        report = run_attack(solver, name=a.solver, families=a.family or None,
                            seeds=tuple(range(a.seeds)), max_seconds=a.max_seconds,
                            max_size=a.max_size)
        if a.json:
            _emit(a, a.solver, {
                "verdict": report.verdict,
                "families": [{"family": f.family, "verdict": f.verdict,
                              "sizes": f.fit.sizes if f.fit else [],
                              "poly_exponent": f.fit.poly_exponent if f.fit else None,
                              "exp_rate": f.fit.exp_rate if f.fit else None}
                             for f in report.families],
                "failures": [t.error for t in report.failures],
            })
            return 0 if not report.failures else 1
        print(report.summary())
        return 0 if not report.failures else 1

    if a.research == "minimize":
        tt = getattr(circuits, RESEARCH_FUNCTIONS[a.function])(a.n)
        result = minimize(tt, a.n, a.max_size)
        if a.json:
            _emit(a, "circuit-minimize", {
                "function": a.function, "n": a.n, "truth_table": tt,
                "size": result.size,
                "gates": result.circuit.gates if result.circuit else None,
            }, result.size)
            return 0 if result.size is not None else 1
        print(f"function: {a.function} on {a.n} inputs (truth table 0x{tt:x})")
        if result.size is None or result.circuit is None:
            print(f"no circuit with at most {a.max_size} gates; every smaller size was refuted")
            return 1
        print(f"exact circuit complexity over the full binary basis: {result.size} gates")
        for g, (op, x, y) in enumerate(result.circuit.gates):
            name = next((k for k, v in circuits.OPS.items() if v == op), f"op{op:04b}")
            print(f"  gate {a.n + g}: {name}(node {x}, node {y})")
        print(f"counting says some {a.n}-input function needs at least "
              f"{circuits.shannon_lower_bound(a.n)} gates")
        return 0

    if a.research == "refute":
        with open(a.file) as fh:
            clauses = parse_dimacs(fh.read())
        if a.width is not None:
            try:
                width = min_refutation_width(clauses, a.width)
            except RuntimeError as exc:
                raise ValueError(f"{exc} (try a smaller --width or a smaller instance)") from exc
            if a.json:
                _emit(a, "resolution-width", width, width)
                return 0 if width is not None else 1
            if width is None:
                print(f"no refutation with clauses of width <= {a.width}")
                return 1
            print(f"smallest refutation width: {width}")
            return 0
        proof = treelike_refutation(clauses)
        if a.json:
            _emit(a, "treelike-resolution", None if proof is None else proof.size,
                  None if proof is None else proof.leaves,
                  status="UNSAT" if proof else "SAT")
            return 0 if proof is not None else 1
        if proof is None:
            print("satisfiable: there is no refutation")
            return 1
        print(f"tree-like resolution refutation: {proof.size} steps, {proof.leaves} leaves")
        print("checked: every step resolves two earlier clauses and the last clause is empty")
        return 0

    if a.research == "barriers":
        items = [{"barrier": name, "key": q.key, "question": q.question,
                  "blocks_on": q.bad_answer} for name, q in barriers.questions()]
        if a.json:
            _emit(a, "barriers", items)
            return 0
        for b in barriers.BARRIERS:
            print(f"{b.name} ({b.authors}, {b.year})")
            print(f"  {b.statement}")
            print(f"  escape: {b.escape}")
            for q in b.questions:
                print(f"  [{q.key}] {q.question}")
            print()
        print("common errors")
        for q in barriers.COMMON_ERRORS:
            print(f"  [{q.key}] {q.question}")
        return 0

    raise ValueError(f"unknown research command {a.research!r}")  # pragma: no cover


def _tsp(a: argparse.Namespace) -> int:
    instance = read_tsplib(a.file) if a.file is not None else None
    n = instance.dimension if instance is not None else (a.n if a.n is not None else 10)
    solver: str | None = a.solver
    limit = TSP_EXACT_LIMITS.get(solver) if solver is not None else None
    if limit is not None and n > limit:
        raise ValueError(f"{solver} is limited to {limit} cities; use --solver two-opt or nearest-neighbor")

    d: Matrix
    if instance is None:
        seed = a.seed if a.seed is not None else 0
        d = random_euclidean(n, seed)
        if solver is None and not a.json:
            nn, two = tsp_nearest_neighbor(d)[0], tsp_two_opt(d)[0]
            print(f"nearest neighbor: {nn}\n2-opt:            {two}")
            if n <= TSP_EXACT_LIMITS["held-karp"]:
                print(f"optimal (Held-Karp): {tsp_held_karp(d)[0]}")
            return 0
    else:
        d = instance.distance_matrix()

    if solver is None:
        solver = "held-karp" if n <= TSP_EXACT_LIMITS["held-karp"] else "two-opt"
    cost, tour = TSP_SOLVERS[solver](d)
    if a.json:
        _emit(a, solver, tour, cost, heuristic=solver not in TSP_EXACT_LIMITS)
        return 0
    evidence = "solver verdict" if solver in TSP_EXACT_LIMITS else "none (heuristic; no optimality claim)"
    print(f"solver: {solver}\ntour: {tour}\ncost: {cost}\nanswer evidence: {evidence}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="nplab", description="np-lab solvers (not a P vs NP proof).")
    ap.add_argument("--version", action="version", version=__version__)
    ap.add_argument("--json", action="store_true", help="emit one machine-readable result")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sat", help="solve a DIMACS CNF file")
    s.add_argument("file")
    s.add_argument("--local-search", action="store_true", help="use WalkSAT (incomplete: UNKNOWN does not prove UNSAT)")
    t = sub.add_parser("tsp", help="solve a TSPLIB file or a random Euclidean TSP")
    t.add_argument("--file", metavar="PATH", help="read a TSPLIB instance instead of generating one")
    t.add_argument("--n", type=int, help="number of random cities (default: 10; incompatible with --file)")
    t.add_argument("--seed", type=int, help="random seed (default: 0; incompatible with --file)")
    t.add_argument("--solver", choices=TSP_SOLVERS,
                   help="choose one solver (default for files: held-karp up to 15 cities, then two-opt)")
    u = sub.add_parser("subset-sum", help="subset sum")
    u.add_argument("nums", type=int, nargs="+")
    u.add_argument("--target", type=int, required=True)
    k = sub.add_parser("knapsack", help="0/1 knapsack, items as WEIGHT:VALUE")
    k.add_argument("items", nargs="*", help="items as weight:value, for example 5:10")
    k.add_argument("--capacity", type=int, required=True)
    vc = sub.add_parser("vertex-cover", help="minimum vertex cover")
    vc.add_argument("--n", type=int, required=True)
    vc.add_argument("--edges", default="", help=GRAPH_HELP)
    vc.add_argument("--k", type=int, help="ask for a cover of size <= k instead of the minimum")
    ind = sub.add_parser("independent-set", help="maximum independent set")
    ind.add_argument("--n", type=int, required=True)
    ind.add_argument("--edges", default="", help=GRAPH_HELP)
    ind.add_argument("--k", type=int, help="ask for an independent set of size >= k")
    cl = sub.add_parser("clique", help="maximum clique")
    cl.add_argument("--n", type=int, required=True)
    cl.add_argument("--edges", default="", help=GRAPH_HELP)
    cl.add_argument("--k", type=int, help="ask for a clique of size >= k")
    col = sub.add_parser("coloring", help="graph coloring")
    col.add_argument("--n", type=int, required=True)
    col.add_argument("--edges", default="", help=GRAPH_HELP)
    col.add_argument("--k", type=int, help="number of colors (default: the chromatic number)")
    ham = sub.add_parser("hamiltonian", help="Hamiltonian cycle")
    ham.add_argument("--n", type=int, required=True)
    ham.add_argument("--edges", default="", help=GRAPH_HELP)
    sc = sub.add_parser("set-cover", help="set cover")
    sc.add_argument("--universe", type=int, required=True, help="universe is {0, ..., U-1}")
    sc.add_argument("--subset", action="append", default=[], help='elements of one subset, for example "0,1"')
    red = sub.add_parser("reductions", help="reductions between problems")
    reds = red.add_subparsers(dest="reduction", required=True)
    r3 = reds.add_parser("sat3-is", help="3-SAT to independent set")
    r3.add_argument("file")
    res = sub.add_parser("research", help="P vs NP research bench: hard instances, claim checking, barriers")
    ress = res.add_subparsers(dest="research", required=True)
    ress.add_parser("families", help="list the hard instance families")
    rep = ress.add_parser("reproduce", help="print one instance as DIMACS CNF")
    rep.add_argument("family")
    rep.add_argument("size", type=int)
    rep.add_argument("--seed", type=int, default=0)
    att = ress.add_parser("attack", help="run a solver over the hard families and fit its growth")
    att.add_argument("--solver", choices=RESEARCH_SOLVERS, default="cdcl")
    att.add_argument("--family", action="append", default=[], help="restrict to one family (repeatable)")
    att.add_argument("--seeds", type=int, default=2, help="instances per size (default: 2)")
    att.add_argument("--max-seconds", type=float, default=2.0,
                     help="stop growing a family once one size costs this long")
    att.add_argument("--max-size", type=int,
                     help="stop at this size, for a run that repeats exactly")
    mini = ress.add_parser("minimize", help="exact circuit complexity of a small function")
    mini.add_argument("--function", choices=RESEARCH_FUNCTIONS, default="parity")
    mini.add_argument("--n", type=int, default=3)
    mini.add_argument("--max-size", type=int, default=6)
    ref = ress.add_parser("refute", help="resolution refutation of a DIMACS file")
    ref.add_argument("file")
    ref.add_argument("--width", type=int, metavar="W",
                     help="instead, find the smallest refutation width up to W")
    ress.add_parser("barriers", help="the checklist a proof sketch has to answer")
    # Accept the flag on either side of the command without resetting a global flag.
    for command in (*sub.choices.values(), r3, *ress.choices.values()):
        command.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    a.started = time.perf_counter()
    if a.cmd == "tsp" and a.file is not None and (a.n is not None or a.seed is not None):
        t.error("--file cannot be combined with --n or --seed")

    try:
        if a.cmd == "sat":
            with open(a.file) as f:
                clauses = parse_dimacs(f.read())
            res = walksat(clauses) if a.local_search else dpll(clauses)
            if res is not None:
                assert check_sat(clauses, res)
            if a.json:
                status = "SAT" if res is not None else ("UNKNOWN" if a.local_search else "UNSAT")
                answer = None
                if res is not None:
                    answer = [v if val else -v for v, val in sorted(res.items())]
                _emit(a, "walksat" if a.local_search else "dpll", answer,
                      status=status, heuristic=a.local_search)
                return {"SAT": 0, "UNSAT": 1, "UNKNOWN": 2}[status]
            if res is None:
                print("UNSAT" if not a.local_search else "UNKNOWN (local search found nothing)")
                return 1 if not a.local_search else 2
            print("SAT")
            print(" ".join([*(str(v if val else -v) for v, val in sorted(res.items())), "0"]))
        elif a.cmd == "tsp":
            return _tsp(a)
        elif a.cmd == "subset-sum":
            solver = subset_sum_meet_in_middle if len(a.nums) <= 40 else subset_sum_dp
            res = solver(a.nums, a.target)
            if a.json:
                _emit(a, solver.__name__, res)
                return 0 if res is not None else 1
            print("no subset" if res is None else f"subset: {res}")
            return 0 if res is not None else 1
        elif a.cmd == "knapsack":
            return _knapsack(a)
        elif a.cmd in ("vertex-cover", "independent-set", "clique"):
            return _graph_problem(a)
        elif a.cmd == "coloring":
            return _coloring(a)
        elif a.cmd == "hamiltonian":
            return _hamiltonian(a)
        elif a.cmd == "set-cover":
            return _set_cover(a)
        elif a.cmd == "reductions":
            return _reduction(a)
        elif a.cmd == "research":
            return _research(a)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
