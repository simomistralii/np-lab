"""Compare SAT solvers on structured families (not random instances).

    python benchmarks/families_benchmark.py [--quick]

Every answer is cross-checked: SAT models are verified, and all solvers must
agree on SAT/UNSAT. Timings are wall-clock on small instances: indicative only.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from nplab import check_sat, dpll, dpll_basic
from nplab.cdcl import cdcl
from nplab.families import pigeonhole, planted_ksat, xor_chain


def run(name, clauses, solvers):
    results = {}
    row = [f"{name:<22}"]
    for sname, fn in solvers.items():
        t = time.perf_counter()
        r = fn(clauses)
        dt = time.perf_counter() - t
        if r is not None and not check_sat(clauses, r):
            raise SystemExit(f"{sname} returned an invalid model on {name}")
        results[sname] = r is not None
        row.append(f"{sname} {dt * 1000:8.1f}ms")
    if len(set(results.values())) != 1:
        raise SystemExit(f"solvers disagree on {name}: {results}")
    row.append("SAT" if next(iter(results.values())) else "UNSAT")
    print("  ".join(row))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    solvers = {"dpll_basic": dpll_basic, "dpll": dpll, "cdcl": cdcl}
    holes = [3, 4] if args.quick else [3, 4, 5, 6]
    for h in holes:
        run(f"pigeonhole({h})", pigeonhole(h), solvers)
    for n in ([9, 15] if args.quick else [9, 15, 25, 41]):
        run(f"xor_chain({n}) UNSAT", xor_chain(n, satisfiable=False), solvers)
    for n in ([30] if args.quick else [30, 50, 70]):
        clauses, _ = planted_ksat(n, int(4.0 * n), seed=1)
        run(f"planted 3-SAT n={n}", clauses, solvers)
    print("all structured-family checks passed")


if __name__ == "__main__":
    main()
