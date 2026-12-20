"""Regenerate docs/benchmarks.md: one table of instances, solvers, times and what backs each answer.

    python benchmarks/bench.py             # full table, writes docs/benchmarks.md
    python benchmarks/bench.py --stdout    # print the table instead of writing it
    python benchmarks/bench.py --quick     # small subset, a few seconds (used in CI)

Every solver runs on the same instance, through the same interface: np-lab's
own solvers wrapped by :mod:`nplab.benchmark`, and the third-party adapters from
:mod:`nplab.adapters` when their dependency is installed. A missing adapter is
named in the document as skipped, never faked.
"""
from __future__ import annotations

import argparse
import datetime
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from nplab import (
    brute_force_sat,
    cdcl,
    dpll,
    random_euclidean,
    random_ksat,
    tsp_brute_force,
    tsp_held_karp,
    tsp_nearest_neighbor,
    tsp_two_opt,
    walksat,
)
from nplab.benchmark import (
    BuiltinSATSolver,
    BuiltinTSPSolver,
    Row,
    benchmark_header,
    format_markdown,
    machine_info,
    run_sat,
    run_tsp,
)
from nplab.families import pigeonhole, planted_ksat
from nplab.plugins import load as load_plugins

DOC = os.path.join(os.path.dirname(__file__), "..", "docs", "benchmarks.md")


def sat_solvers(adapters: bool, plugins: bool = False) -> list:
    solvers = [
        BuiltinSATSolver("np-lab:brute-force", brute_force_sat, max_size=20),
        BuiltinSATSolver("np-lab:dpll", dpll),
        BuiltinSATSolver("np-lab:cdcl", cdcl),
        BuiltinSATSolver("np-lab:walksat", walksat, proven=False),
    ]
    if adapters:
        from nplab.adapters import PySATSolver

        solvers += [PySATSolver("minisat22"), PySATSolver("glucose4")]
    if plugins:
        solvers += load_plugins("sat")
    return solvers


def tsp_solvers(adapters: bool, plugins: bool = False) -> list:
    solvers = [
        BuiltinTSPSolver("np-lab:brute-force", tsp_brute_force, max_size=10),
        BuiltinTSPSolver("np-lab:held-karp", tsp_held_karp, max_size=14),
        BuiltinTSPSolver("np-lab:nearest-neighbour", tsp_nearest_neighbor, proven=False),
        BuiltinTSPSolver("np-lab:2-opt", tsp_two_opt, proven=False),
    ]
    if adapters:
        from nplab.adapters import ORToolsTSPSolver

        solvers.append(ORToolsTSPSolver(time_limit=5.0))
    if plugins:
        solvers += load_plugins("tsp")
    return solvers


def sat_instances(quick: bool) -> list[tuple[str, list[list[int]], int]]:
    sizes = (20,) if quick else (20, 40, 60, 100)
    out = []
    for n in sizes:
        out.append((f"random 3-SAT, 4.3 clauses per variable (n={n})", random_ksat(n, int(4.3 * n), 3, seed=0), n))
    holes = (5,) if quick else (6, 7)
    for h in holes:
        out.append((f"pigeonhole PHP({h + 1},{h}), unsatisfiable", pigeonhole(h), h * (h + 1)))
    if not quick:
        clauses, _ = planted_ksat(40, 170, 3, seed=0)
        out.append(("planted 3-SAT, satisfiable by construction (n=40)", clauses, 40))
    return out


def tsp_instances(quick: bool) -> list[tuple[str, list[list[int]], int]]:
    sizes = (10,) if quick else (10, 14, 20, 30, 50)
    return [(f"Euclidean TSP, random points (n={n}, seed 0)", random_euclidean(n, seed=0), n) for n in sizes]


def adapter_state(adapters: bool) -> dict[str, str]:
    """Which adapters ran and which were skipped, with the reason."""
    state = {}
    for label, module in (("PySAT", "pysat"), ("OR-tools", "ortools")):
        if not adapters:
            state[label] = "skipped: run without --no-adapters to include it"
            continue
        try:
            __import__(module)
        except ImportError:
            state[label] = f"skipped: {module} not installed (`pip install np-hard-lab[adapters]`)"
        else:
            state[label] = "included"
    return state


def build(
    quick: bool = False, adapters: bool = True, plugins: bool = False
) -> tuple[list[Row], dict[str, str], dict[str, str]]:
    info = machine_info()
    state = adapter_state(adapters)
    use_adapters = all(value == "included" for value in state.values()) and adapters
    rows: list[Row] = []
    for family, clauses, size in sat_instances(quick):
        rows += run_sat(family, clauses, size, sat_solvers(use_adapters, plugins))
    for family, matrix, _size in tsp_instances(quick):
        rows += run_tsp(family, matrix, tsp_solvers(use_adapters, plugins))
    return rows, info, state


def document(rows: list[Row], info: dict[str, str], state: dict[str, str]) -> str:
    adapters = ", ".join(f"{name} {value}" for name, value in state.items())
    extra = {
        "Instances": "random 3-SAT at the 4.3 clauses-per-variable ratio and pigeonhole formulas "
        "from `nplab.families`, Euclidean points from `nplab.random_euclidean`, all seeded, so the "
        "same instances come back on every run.",
        "Solvers": "np-lab's own solvers through `nplab.benchmark`, plus the PySAT and OR-tools "
        "adapters from `nplab.adapters` when installed. Nothing is vendored: the adapters call "
        "the libraries as installed.",
        "Adapters": adapters,
        "Reproduce": "`python benchmarks/bench.py` (about a minute; `--quick` for a few seconds).",
    }
    today = datetime.date.today().isoformat()
    return (
        "# Benchmarks\n\n"
        f"Generated on {today} by `python benchmarks/bench.py`. "
        "This file is written by that script, not edited by hand.\n\n"
        + benchmark_header(info)
        + "\n"
        + format_markdown(rows, info, extra)
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="small subset, a few seconds")
    parser.add_argument("--stdout", action="store_true", help="print instead of writing docs/benchmarks.md")
    parser.add_argument("--no-adapters", action="store_true", help="skip the third-party adapters")
    parser.add_argument(
        "--plugins",
        action="store_true",
        help="also run solvers registered through nplab.plugins, including installed entry points",
    )
    args = parser.parse_args(argv)
    rows, info, state = build(quick=args.quick, adapters=not args.no_adapters, plugins=args.plugins)
    text = document(rows, info, state)
    if args.stdout or args.quick:
        sys.stdout.write(text)
        return 0
    with open(DOC, "w", encoding="utf-8") as handle:
        handle.write(text)
    print(f"wrote {os.path.relpath(DOC)}: {len(rows)} rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
