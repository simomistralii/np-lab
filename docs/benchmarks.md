# Benchmarks

Generated on 2026-12-26 by `python benchmarks/bench.py`. This file is written by that script, not edited by hand.

Every number below was produced by one command, `python benchmarks/bench.py`, on one machine: Windows-11-10.0.26300-SP0, Intel64 Family 6 Model 186 Stepping 2, GenuineIntel, 12 CPUs, Python 3.12.14 (CPython). Each cell is a single run of one solver on one instance, timed with `time.perf_counter()`, so expect small variation between runs and larger differences on other hardware. Regenerate the table on your own machine with that command; `--quick` runs a smaller subset.

"Answer evidence" says what backs each answer, and it is not the same thing everywhere. `witness verified` is a satisfiable answer whose assignment the harness checked against the formula itself, so it is confirmed independently of the solver that found it. `solver verdict` is the producing program's own claim, which np-lab does not check: for an unsatisfiable answer a complete solver said so, and no refutation is exported or verified; for a TSP cost the tour came either from an algorithm that is exact on that instance (brute force, Held-Karp) or from CP-SAT reporting an optimal status before its time limit. `none` means no claim at all: a heuristic tour that may be bettered, or `unknown` from an incomplete search that ran out of its budget. For vertex cover, the harness checks that every returned cover covers every edge, but does not independently check minimality: exact rows use `solver verdict` and 2-approximation rows use `none`. np-lab implements no SAT or TSP certificate checking.

| Instance family | Size | Solver | Time (s) | Answer | Answer evidence |
| --- | ---: | --- | ---: | ---: | :---: |
| random 3-SAT, 4.3 clauses per variable (n=20) | 20 | np-lab:brute-force | 3.517 | SAT | witness verified |
| random 3-SAT, 4.3 clauses per variable (n=20) | 20 | np-lab:dpll | 0.002 | SAT | witness verified |
| random 3-SAT, 4.3 clauses per variable (n=20) | 20 | np-lab:cdcl | 0.001 | SAT | witness verified |
| random 3-SAT, 4.3 clauses per variable (n=20) | 20 | np-lab:walksat | 0.004 | SAT | witness verified |
| random 3-SAT, 4.3 clauses per variable (n=20) | 20 | pysat:minisat22 | 0.003 | SAT | witness verified |
| random 3-SAT, 4.3 clauses per variable (n=20) | 20 | pysat:glucose4 | 0.001 | SAT | witness verified |
| random 3-SAT, 4.3 clauses per variable (n=40) | 40 | np-lab:dpll | 0.033 | UNSAT | solver verdict |
| random 3-SAT, 4.3 clauses per variable (n=40) | 40 | np-lab:cdcl | 0.006 | UNSAT | solver verdict |
| random 3-SAT, 4.3 clauses per variable (n=40) | 40 | np-lab:walksat | 30.332 | unknown | none |
| random 3-SAT, 4.3 clauses per variable (n=40) | 40 | pysat:minisat22 | 0.001 | UNSAT | solver verdict |
| random 3-SAT, 4.3 clauses per variable (n=40) | 40 | pysat:glucose4 | 0.001 | UNSAT | solver verdict |
| random 3-SAT, 4.3 clauses per variable (n=60) | 60 | np-lab:dpll | 0.105 | SAT | witness verified |
| random 3-SAT, 4.3 clauses per variable (n=60) | 60 | np-lab:cdcl | 0.018 | SAT | witness verified |
| random 3-SAT, 4.3 clauses per variable (n=60) | 60 | np-lab:walksat | 0.041 | SAT | witness verified |
| random 3-SAT, 4.3 clauses per variable (n=60) | 60 | pysat:minisat22 | 0.001 | SAT | witness verified |
| random 3-SAT, 4.3 clauses per variable (n=60) | 60 | pysat:glucose4 | 0.001 | SAT | witness verified |
| random 3-SAT, 4.3 clauses per variable (n=100) | 100 | np-lab:dpll | 0.357 | SAT | witness verified |
| random 3-SAT, 4.3 clauses per variable (n=100) | 100 | np-lab:cdcl | 0.044 | SAT | witness verified |
| random 3-SAT, 4.3 clauses per variable (n=100) | 100 | np-lab:walksat | 63.418 | unknown | none |
| random 3-SAT, 4.3 clauses per variable (n=100) | 100 | pysat:minisat22 | 0.001 | SAT | witness verified |
| random 3-SAT, 4.3 clauses per variable (n=100) | 100 | pysat:glucose4 | 0.002 | SAT | witness verified |
| pigeonhole PHP(7,6), unsatisfiable | 42 | np-lab:dpll | 0.068 | UNSAT | solver verdict |
| pigeonhole PHP(7,6), unsatisfiable | 42 | np-lab:cdcl | 0.132 | UNSAT | solver verdict |
| pigeonhole PHP(7,6), unsatisfiable | 42 | np-lab:walksat | 21.145 | unknown | none |
| pigeonhole PHP(7,6), unsatisfiable | 42 | pysat:minisat22 | 0.006 | UNSAT | solver verdict |
| pigeonhole PHP(7,6), unsatisfiable | 42 | pysat:glucose4 | 0.011 | UNSAT | solver verdict |
| pigeonhole PHP(8,7), unsatisfiable | 56 | np-lab:dpll | 0.538 | UNSAT | solver verdict |
| pigeonhole PHP(8,7), unsatisfiable | 56 | np-lab:cdcl | 1.824 | UNSAT | solver verdict |
| pigeonhole PHP(8,7), unsatisfiable | 56 | np-lab:walksat | 33.054 | unknown | none |
| pigeonhole PHP(8,7), unsatisfiable | 56 | pysat:minisat22 | 0.093 | UNSAT | solver verdict |
| pigeonhole PHP(8,7), unsatisfiable | 56 | pysat:glucose4 | 0.200 | UNSAT | solver verdict |
| planted 3-SAT, satisfiable by construction (n=40) | 40 | np-lab:dpll | 0.004 | SAT | witness verified |
| planted 3-SAT, satisfiable by construction (n=40) | 40 | np-lab:cdcl | 0.002 | SAT | witness verified |
| planted 3-SAT, satisfiable by construction (n=40) | 40 | np-lab:walksat | 0.001 | SAT | witness verified |
| planted 3-SAT, satisfiable by construction (n=40) | 40 | pysat:minisat22 | 0.001 | SAT | witness verified |
| planted 3-SAT, satisfiable by construction (n=40) | 40 | pysat:glucose4 | 0.001 | SAT | witness verified |
| Euclidean TSP, random points (n=10, seed 0) | 10 | np-lab:brute-force | 0.900 | 239 | solver verdict |
| Euclidean TSP, random points (n=10, seed 0) | 10 | np-lab:held-karp | 0.026 | 239 | solver verdict |
| Euclidean TSP, random points (n=10, seed 0) | 10 | np-lab:nearest-neighbour | 0.000 | 268 | none |
| Euclidean TSP, random points (n=10, seed 0) | 10 | np-lab:2-opt | 0.000 | 239 | none |
| Euclidean TSP, random points (n=10, seed 0) | 10 | ortools:cpsat | 0.198 | 239 | solver verdict |
| Euclidean TSP, random points (n=14, seed 0) | 14 | np-lab:held-karp | 1.943 | 258 | solver verdict |
| Euclidean TSP, random points (n=14, seed 0) | 14 | np-lab:nearest-neighbour | 0.000 | 286 | none |
| Euclidean TSP, random points (n=14, seed 0) | 14 | np-lab:2-opt | 0.001 | 258 | none |
| Euclidean TSP, random points (n=14, seed 0) | 14 | ortools:cpsat | 0.059 | 258 | solver verdict |
| Euclidean TSP, random points (n=20, seed 0) | 20 | np-lab:nearest-neighbour | 0.000 | 332 | none |
| Euclidean TSP, random points (n=20, seed 0) | 20 | np-lab:2-opt | 0.001 | 316 | none |
| Euclidean TSP, random points (n=20, seed 0) | 20 | ortools:cpsat | 0.175 | 299 | solver verdict |
| Euclidean TSP, random points (n=30, seed 0) | 30 | np-lab:nearest-neighbour | 0.000 | 534 | none |
| Euclidean TSP, random points (n=30, seed 0) | 30 | np-lab:2-opt | 0.008 | 471 | none |
| Euclidean TSP, random points (n=30, seed 0) | 30 | ortools:cpsat | 4.636 | 449 | solver verdict |
| Euclidean TSP, random points (n=50, seed 0) | 50 | np-lab:nearest-neighbour | 0.000 | 679 | none |
| Euclidean TSP, random points (n=50, seed 0) | 50 | np-lab:2-opt | 0.039 | 552 | none |
| Euclidean TSP, random points (n=50, seed 0) | 50 | ortools:cpsat | 5.073 | 605 | none |
| Path (n=20) | 20 | np-lab:brute-force | 0.925 | 10 | solver verdict |
| Path (n=20) | 20 | np-lab:2-approx | 0.000 | 20 | none |
| Path (n=40) | 40 | np-lab:2-approx | 0.000 | 40 | none |
| Cycle (n=20) | 20 | np-lab:brute-force | 0.884 | 10 | solver verdict |
| Cycle (n=20) | 20 | np-lab:2-approx | 0.000 | 20 | none |
| Cycle (n=40) | 40 | np-lab:2-approx | 0.000 | 40 | none |
| Complete graph K10 | 10 | np-lab:brute-force | 0.002 | 9 | solver verdict |
| Complete graph K10 | 10 | np-lab:2-approx | 0.000 | 10 | none |
| Complete graph K20 | 20 | np-lab:brute-force | 3.863 | 19 | solver verdict |
| Complete graph K20 | 20 | np-lab:2-approx | 0.000 | 20 | none |
| Complete bipartite K5,5 | 10 | np-lab:brute-force | 0.001 | 5 | solver verdict |
| Complete bipartite K5,5 | 10 | np-lab:2-approx | 0.000 | 10 | none |
| Complete bipartite K10,10 | 20 | np-lab:brute-force | 0.993 | 10 | solver verdict |
| Complete bipartite K10,10 | 20 | np-lab:2-approx | 0.000 | 20 | none |
| Grid 4x4 | 16 | np-lab:brute-force | 0.053 | 8 | solver verdict |
| Grid 4x4 | 16 | np-lab:2-approx | 0.000 | 16 | none |
| Grid 10x10 | 100 | np-lab:2-approx | 0.000 | 100 | none |
| Petersen graph | 10 | np-lab:brute-force | 0.001 | 6 | solver verdict |
| Petersen graph | 10 | np-lab:2-approx | 0.000 | 10 | none |
| Random graph G(20, 0.25), seed 0 | 20 | np-lab:brute-force | 1.051 | 10 | solver verdict |
| Random graph G(20, 0.25), seed 0 | 20 | np-lab:2-approx | 0.000 | 16 | none |
| Random graph G(22, 0.25), seed 1 | 22 | np-lab:brute-force | 8.650 | 14 | solver verdict |
| Random graph G(22, 0.25), seed 1 | 22 | np-lab:2-approx | 0.000 | 20 | none |
| Random graph G(40, 0.25), seed 0 | 40 | np-lab:2-approx | 0.000 | 36 | none |

- **Instances**: random 3-SAT at the 4.3 clauses-per-variable ratio and pigeonhole formulas from `nplab.families`, Euclidean points from `nplab.random_euclidean`, and path, cycle, complete, complete bipartite, grid, Petersen, and seeded random graph instances from `nplab.families`, so the same instances come back on every run.
- **Solvers**: np-lab's own SAT, TSP, and vertex-cover solvers through `nplab.benchmark`, plus the PySAT and OR-tools adapters from `nplab.adapters` when installed. Nothing is vendored: the adapters call the libraries as installed.
- **Adapters**: PySAT included, OR-tools included
- **Reproduce**: `python benchmarks/bench.py` (runtime varies by machine; `--quick` runs a smaller subset).
