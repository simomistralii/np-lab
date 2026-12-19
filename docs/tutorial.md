# np-lab in twenty minutes

A walkthrough of np-lab 0.8.0 for someone who writes Python and has not used a SAT solver before. In twenty minutes you will build a small instance, solve it two ways, load the two file formats the field uses, and read the project's benchmark table.

Every command and every output below is real: the commands were run in a fresh virtual environment with `np-hard-lab` installed from PyPI, and the outputs are what they printed. The timings come from one machine, so expect different numbers on yours, in the same order of magnitude.

There is a notebook version of this walkthrough at [examples/tutorial.ipynb](../examples/tutorial.ipynb), with the same steps and the outputs saved, if you would rather read it in a browser or run it cell by cell.

## Install and check

```bash
python -m pip install np-hard-lab
python -c "import nplab; print(nplab.__version__)"
```

Output:

```text
Collecting np-hard-lab
  Downloading np_hard_lab-0.8.0-py3-none-any.whl (50 kB)
Installing collected packages: np-hard-lab
Successfully installed np-hard-lab-0.8.0
0.8.0
```

The package on PyPI is `np-hard-lab` and the module you import is `nplab`; the name `np-lab` was already too close to an existing project on PyPI. Python 3.10 or newer.

## One small instance

SAT is the plainest NP-hard problem, and the one the rest of the field is defined against. There are boolean variables, and clauses that each need at least one true literal. A literal is a variable (`3`) or its negation (`-3`), so `[1, 2]` means "x1 or x2". A list of clauses is a formula in conjunctive normal form, which is what every SAT solver in the world reads.

This instance has three variables and four clauses:

```python
from nplab import brute_force_sat, check_sat, dpll

# (x1 or x2) and (not x1 or x3) and (not x2 or not x3) and (x1 or not x3)
clauses = [[1, 2], [-1, 3], [-2, -3], [1, -3]]

model_brute = brute_force_sat(clauses)
model_dpll = dpll(clauses)

print("brute force:", dict(sorted(model_brute.items())))
print("dpll:       ", dict(sorted(model_dpll.items())))
print("both satisfy the formula:", check_sat(clauses, model_brute), check_sat(clauses, model_dpll))
```

Output:

```text
brute force: {1: False, 2: True, 3: False}
dpll:        {1: True, 2: False, 3: True}
both satisfy the formula: True True
```

Two solvers, two answers, and both answers are correct. `brute_force_sat` walks the assignments in order until one satisfies every clause. `dpll` picks a variable, propagates what follows from that choice, and abandons a branch as soon as a clause can no longer be satisfied. `check_sat` is the package checking its own work: it takes a formula and a proposed assignment and says whether the assignment satisfies it.

The models differ because this formula has more than one solution, and each solver stops at the first one it reaches. If you want the assignment a specific solver chose, that is what you get; if you want to know whether the formula can be satisfied at all, any model will do.

## The same answer at different speeds

Twenty variables is where brute force stops being free: 2^20 assignments, each needing a pass over the clauses.

```python
import time

from nplab import random_ksat

clauses_20 = random_ksat(n=20, m=86, seed=0)


def timed(solve, instance):
    start = time.perf_counter()
    answer = solve(instance)
    return answer, time.perf_counter() - start


model_brute, seconds_brute = timed(brute_force_sat, clauses_20)
model_dpll, seconds_dpll = timed(dpll, clauses_20)

print(f"brute force: {seconds_brute:.3f} s")
print(f"dpll:        {seconds_dpll * 1000:.2f} ms")
print(f"dpll was {seconds_brute / seconds_dpll:.0f} times faster on this run")
print("both found a model:", model_brute is not None, model_dpll is not None)
print("brute-force model checks out:", check_sat(clauses_20, model_brute))
print("dpll model checks out:       ", check_sat(clauses_20, model_dpll))
```

Output:

```text
brute force: 0.736 s
dpll:        0.49 ms
dpll was 1494 times faster on this run
both found a model: True True
brute-force model checks out: True
dpll model checks out:        True
```

Both solvers answer the same question, and both models check out against the formula. The time is what separates them: brute force tried assignments until one worked, and DPLL reached a satisfying assignment after a handful of decisions, discarding most of the space on the way. On this run the difference is three orders of magnitude, and it grows with the instance.

That gap is the whole point of the field. It does not put SAT in P: DPLL is still exponential in the worst case, and there are instances where it is no better than brute force. It changes which instances you can finish today.

### What "no answer" means

When a formula has no solution, a complete solver returns `None`, and that `None` is a proof: it has ruled out every assignment. This matters because the same `None` from an incomplete solver means something much weaker. `walksat` is a local search that flips variables and gives up when its budget runs out, so `None` from WalkSAT means "found nothing", never "unsatisfiable". Complete solvers in this package are `brute_force_sat`, `dpll`, `dpll_basic` and `cdcl`.

The pigeonhole family is unsatisfiable by construction: seven pigeons, six holes, and one clause saying no two pigeons share a hole.

```python
from nplab import cdcl
from nplab.families import pigeonhole

unsat = pigeonhole(7)

answer_dpll, seconds_dpll = timed(dpll, unsat)
answer_cdcl, seconds_cdcl = timed(cdcl, unsat)

print(f"dpll: {answer_dpll} in {seconds_dpll:.3f} s")
print(f"cdcl: {answer_cdcl} in {seconds_cdcl:.3f} s")
```

Output:

```text
dpll: None in 0.259 s
cdcl: None in 0.747 s
```

Both complete solvers agree that there is no model, and both are right. DPLL is faster here; CDCL learns a clause from every conflict and usually wins on larger structured instances, which is why the published table carries both.

## Reading a DIMACS file

DIMACS CNF is the format SAT solvers exchange. A `p cnf <variables> <clauses>` header, then one clause per line, each a row of non-zero literals terminated by `0`. If someone hands you an instance from MiniSat, CaDiCaL or a competition archive, it will be in this format.

`write_dimacs_cnf` and `read_dimacs_cnf` take a path or an open file, so an instance can go out to another tool and come back. This writes the four-clause instance from the top of the page, prints the file, reads it back and solves the result:

```python
import tempfile
from pathlib import Path

from nplab import read_dimacs_cnf, write_dimacs_cnf

with tempfile.TemporaryDirectory() as directory:
    cnf_path = Path(directory) / "example.cnf"
    write_dimacs_cnf(clauses, cnf_path)
    print(cnf_path.read_text(), end="")
    restored = read_dimacs_cnf(cnf_path)

print("same clauses back:", restored == clauses)
print("dpll:", dict(sorted(dpll(restored).items())))
```

Output:

```text
p cnf 3 4
1 2 0
-1 3 0
-2 -3 0
1 -3 0
same clauses back: True
dpll: {1: True, 2: False, 3: True}
```

The code above writes into a temporary directory so nothing is left behind. To read a file of your own, pass its path: `read_dimacs_cnf("problem.cnf")`.

The header is checked, not trusted. A clause count that disagrees with the header, a clause with no terminating `0`, a literal past the declared variable count, or a malformed header raises `ValueError` naming the line, and a read from a file adds the file name. Older files with no header still parse.

The same instance from the command line, without writing any Python:

```bash
python -c "from nplab import write_dimacs_cnf; write_dimacs_cnf([[1, 2], [-1, 3], [-2, -3], [1, -3]], 'example.cnf')"
python -m nplab sat example.cnf
```

Output:

```text
SAT
1 -2 3 0
```

`SAT` and a model, or `UNSAT` when there is none, and the exit code is 0 when it found a solution and 1 when there is none. Delete `example.cnf` afterwards; the rest of the page keeps its files in temporary directories.

## Reading a TSPLIB file

TSPLIB is the travelling salesman format, and the name of the instance library that people quote results on (berlin52 and the rest). `TSPLIBInstance` holds either coordinates or a distance matrix, `write_tsplib` and `read_tsplib` move it in and out, and `distance_matrix()` returns the matrix that every TSP solver in the package takes.

Five cities: the corners of a 4 by 3 rectangle, and one city above the middle.

```python
from nplab import (
    TSPLIBInstance,
    read_tsplib,
    tsp_held_karp,
    tsp_nearest_neighbor,
    tsp_two_opt,
    write_tsplib,
)

cities = [(0, 0), (0, 3), (4, 0), (4, 3), (2, 6)]
instance = TSPLIBInstance(name="five_cities", dimension=5, edge_weight_type="EUC_2D", coords=cities)

with tempfile.TemporaryDirectory() as directory:
    tsp_path = Path(directory) / "five.tsp"
    write_tsplib(instance, tsp_path)
    print(tsp_path.read_text(), end="")
    matrix = read_tsplib(tsp_path).distance_matrix()

best_cost, best_tour = tsp_held_karp(matrix)
neighbour_cost, neighbour_tour = tsp_nearest_neighbor(matrix)
two_opt_cost, two_opt_tour = tsp_two_opt(matrix, neighbour_tour)

print("held-karp:        ", best_cost, best_tour)
print("nearest neighbour:", neighbour_cost, neighbour_tour)
print("2-opt from there: ", two_opt_cost, two_opt_tour)
```

Output:

```text
NAME: five_cities
TYPE: TSP
DIMENSION: 5
EDGE_WEIGHT_TYPE: EUC_2D
NODE_COORD_SECTION
1 0 0
2 0 3
3 4 0
4 4 3
5 2 6
EOF
held-karp:         18 [0, 2, 3, 4, 1, 0]
nearest neighbour: 22 [0, 1, 3, 2, 4, 0]
2-opt from there:  18 [0, 2, 3, 4, 1, 0]
```

`tsp_held_karp` is exact: it is the dynamic program over subsets, O(n^2 2^n), and it proves the 18 is optimal. `tsp_nearest_neighbor` is the greedy tour and lands 4 above the best one. `tsp_two_opt` improves a tour by reversing segments, and here it recovers the optimal tour from the greedy one.

Note what the last line does and does not tell you. The 2-opt answer happens to be optimal, and 2-opt has no way of knowing that; on a larger instance it would return a good tour with no proof attached. That distinction is the reason the benchmark table below has an "Answer evidence" column.

You can also write those five cities to a file and run the CLI:

```bash
python -c "from nplab import TSPLIBInstance, write_tsplib; write_tsplib(TSPLIBInstance.from_coords([(0, 0), (0, 3), (4, 0), (4, 3), (2, 6)]), 'five.tsp')"
python -m nplab tsp --file five.tsp --solver two-opt
```

Output (city numbers are zero-based indices in the loaded distance matrix):

```text
solver: two-opt
tour: [0, 2, 3, 4, 1, 0]
cost: 18
answer evidence: none (heuristic; no optimality claim)
```

Omitting `--solver` on a file selects Held–Karp up to 15 cities, and 2-opt for larger files.
An explicitly selected exact solver checks its size limit (15 for Held–Karp, 10 for brute force);
use `--solver two-opt` or `--solver nearest-neighbor` above those limits.
The `--n` and `--seed` flags are only for random instances, not `--file`. Delete `five.tsp` afterwards.

Supported TSPLIB is `TYPE: TSP` and `TYPE: ATSP`, `EDGE_WEIGHT_TYPE: EUC_2D`, `CEIL_2D`, `GEO`, `ATT`, `EUC_3D`, `MAN_2D`, `MAX_2D` and `EXPLICIT`, with `FULL_MATRIX` and all eight triangular formats listed in [Interoperability](interop.md#tsplib). For `UPPER_DIAG_ROW`, each row starts at its diagonal entry and continues to the right. Writers always emit explicit weights as `FULL_MATRIX`. `XRAY1` and the sparse explicit formats raise `ValueError` naming what is supported, rather than guessing a distance function and silently changing the instance.

## The benchmark harness on a small set

`nplab.benchmark` is the harness behind the project's published table. Every solver, np-lab's own or a third-party adapter, is wrapped in the same interface and timed on the same instance, and each row records whether the answer is a proof. `run_sat` and `run_tsp` produce the rows; `format_markdown` renders the table.

This runs four SAT solvers on the 20-variable instance from earlier and four TSP solvers on a 10-city Euclidean instance:

```python
from nplab import random_euclidean, tsp_brute_force, walksat
from nplab.benchmark import BuiltinSATSolver, BuiltinTSPSolver, format_markdown, run_sat, run_tsp

sat_solvers = [
    BuiltinSATSolver("brute-force", brute_force_sat, max_size=20),
    BuiltinSATSolver("dpll", dpll),
    BuiltinSATSolver("cdcl", cdcl),
    BuiltinSATSolver("walksat", walksat, proven=False),
]
print(format_markdown(run_sat("random 3-SAT (n=20, m=86)", clauses_20, 20, sat_solvers)))

tsp_solvers = [
    BuiltinTSPSolver("brute-force", tsp_brute_force, max_size=10),
    BuiltinTSPSolver("held-karp", tsp_held_karp),
    BuiltinTSPSolver("nearest-neighbour", tsp_nearest_neighbor, proven=False),
    BuiltinTSPSolver("2-opt", lambda m: tsp_two_opt(m, tsp_nearest_neighbor(m)[1]), proven=False),
]
print(format_markdown(run_tsp("Euclidean TSP (n=10, seed 0)", random_euclidean(10, seed=0), tsp_solvers)))
```

Output:

```text
| Instance family | Size | Solver | Time (s) | Answer | Answer evidence |
| --- | ---: | --- | ---: | ---: | :---: |
| random 3-SAT (n=20, m=86) | 20 | brute-force | 0.718 | SAT | witness verified |
| random 3-SAT (n=20, m=86) | 20 | dpll | 0.001 | SAT | witness verified |
| random 3-SAT (n=20, m=86) | 20 | cdcl | 0.000 | SAT | witness verified |
| random 3-SAT (n=20, m=86) | 20 | walksat | 0.001 | SAT | witness verified |

| Instance family | Size | Solver | Time (s) | Answer | Answer evidence |
| --- | ---: | --- | ---: | ---: | :---: |
| Euclidean TSP (n=10, seed 0) | 10 | brute-force | 0.310 | 239 | solver verdict |
| Euclidean TSP (n=10, seed 0) | 10 | held-karp | 0.014 | 239 | solver verdict |
| Euclidean TSP (n=10, seed 0) | 10 | nearest-neighbour | 0.000 | 268 | none |
| Euclidean TSP (n=10, seed 0) | 10 | 2-opt | 0.000 | 239 | none |
```

Two columns carry the meaning. **Answer** is what the solver returned. **Answer evidence** says what backs it: `witness verified` means the assignment was checked against the formula, `solver verdict` means a complete solver or an exact algorithm claimed it and np-lab did not check the claim, and `none` means a heuristic guess that a better answer could replace.

Three things to notice in the table:

- Brute force and DPLL agree, and their times are far apart. Same answer, different cost.
- WalkSAT is marked `witness verified` even though it is incomplete. It found a model, the harness checked that model against the formula, and a checked model settles satisfiability no matter which solver produced it.
- The 2-opt tour costs the same as the optimum and is still marked `none`, because 2-opt makes no claim it can back. On the 10-city instance it got lucky; the table reports what each solver knows, not what turned out to be true.

That last column is why the harness exists. A table of times alone would let a fast heuristic look like a solver, and a table of costs alone would let an unproven tour look optimal.

The published table in [docs/benchmarks.md](benchmarks.md) runs the same harness over larger instances and puts np-lab's solvers next to MiniSat 2.2, Glucose 4 and OR-tools CP-SAT. It is generated by `python benchmarks/bench.py` in the repository, with the machine and Python version recorded, never edited by hand.

## Where to go next

- **The benchmarks page**: [docs/benchmarks.md](benchmarks.md) has the full table, what it says about pure-Python solvers against compiled ones, and how to regenerate it on your own machine.
- **Something to work on**: the [good first issues](https://github.com/simomistralii/np-lab/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) are small and self-contained.
- **Contributing**: [CONTRIBUTING.md](../CONTRIBUTING.md) covers the development setup, the test suite and what a good pull request looks like. If you are not sure where to start, open an issue and ask.
