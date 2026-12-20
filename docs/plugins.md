# Plugins: put your solver in the comparison

np-lab's benchmark is worth something only if it can include solvers it does not
own. A plugin lets you drop your own SAT or TSP solver into the same table, on
the same instances, timed the same way, with the same evidence column. Nothing
about the harness changes: your solver is wrapped in the same interface np-lab's
own solvers use, and it earns its row the way they do.

## The shortest path

```python
from nplab.benchmark import SATSolution
from nplab.plugins import PluginSolver, register

def solve(clauses):
    # ... your search here ...
    return SATSolution(satisfiable=True, model={1: True, 2: False}, proven=False)

register(PluginSolver(name="my-sat", problem="sat", solve_fn=solve, complete=False))
```

Then run the table with plugins included:

```sh
python benchmarks/bench.py --plugins
```

`register()` is for a script or a notebook. For a package other people install,
see [Shipping it as a package](#shipping-it-as-a-package).

## What a plugin returns

A SAT plugin returns `nplab.benchmark.SATSolution(satisfiable, model, proven)`:

- `satisfiable=True` with `model` as a `{variable: bool}` dict. The harness
  checks the assignment against the formula itself.
- `satisfiable=False` when you claim the formula is unsatisfiable.
- `satisfiable=None` when your search gave up without an answer.

A TSP plugin returns `nplab.benchmark.TSPSolution(cost, tour, proven_optimal)`
with `tour` a closed list of city indices, or `cost=None, tour=None` when it
found nothing.

`complete=True` is your declaration that the solver answers for the whole
instance: it can say unsatisfiable, or that a tour is optimal. Leave it `False`
for a heuristic, and the table will say so.

## What the harness checks, and what it will not believe

The evidence column is computed by the harness from what it could verify. A
plugin cannot set it, and it does not travel with your result.

| Your answer | What the table shows |
| --- | --- |
| SAT, with a model that checks out | `witness verified` |
| SAT, with a model that does not check out, or no model | `error` |
| UNSAT, and you declared `complete=True` | `solver verdict` |
| UNSAT, but you declared `complete=False` | no answer, evidence `none` |
| A valid tour, `proven_optimal=True`, `complete=True` | `solver verdict` |
| A valid tour, `proven_optimal=True`, `complete=False` | `none`, because an incomplete search proves nothing |
| A tour that is not a tour, or a cost that does not match its own tour | `error` |
| A proven answer that contradicts a proven answer another solver gave | `conflict`, and the run continues |
| An exception from your code | one `error` row, and the rest of the table still runs |

`witness verified` is the only column that means the harness checked the answer
itself, and the only way to get it is to hand over a model that survives the
check. np-lab checks no refutations and no optimality certificates, so nothing
else can reach that column, whoever wrote the solver.

## Shipping it as a package

Declare an entry point and the plugin is found when someone runs the benchmark
with `--plugins`:

```toml
[project.entry-points."nplab.solvers"]
my-sat = "my_package:make_solvers"
```

`make_solvers()` returns one `PluginSolver` or a list of them:

```python
from nplab.benchmark import SATSolution
from nplab.plugins import PluginSolver

def make_solvers():
    return PluginSolver(name="my-sat", problem="sat", solve_fn=solve, complete=False)
```

A package that fails to import, or returns something that is not a
`PluginSolver`, is skipped, so one broken plugin cannot stop the table.

## Worked example: OR-tools CP-SAT as a plugin

This is a solver np-lab does not own, wrapped from scratch, the way a third
party would write it. It needs `pip install ortools`; it uses integer distances
because CP-SAT works in integers.

```python
from ortools.sat.python import cp_model

from nplab.benchmark import TSPSolution
from nplab.plugins import PluginSolver, register
from nplab.tsp import is_valid_tour, tour_cost


def solve(matrix, time_limit=5.0):
    n = len(matrix)
    # CP-SAT works in integers. Refuse fractional distances rather than rounding
    # them, because rounding changes the instance and any optimality claim with it.
    if any(float(value) != int(value) for row in matrix for value in row):
        raise ValueError("CP-SAT needs integer distances; use TSPLIB EUC_2D or nplab.random_euclidean")
    model = cp_model.CpModel()
    arc = {(i, j): model.NewBoolVar(f"x_{i}_{j}") for i in range(n) for j in range(n) if i != j}
    for i in range(n):
        model.AddExactlyOne([arc[i, j] for j in range(n) if j != i])
        model.AddExactlyOne([arc[j, i] for j in range(n) if j != i])
    model.AddCircuit([(i, j, var) for (i, j), var in arc.items()])
    model.Minimize(sum(int(matrix[i][j]) * arc[i, j] for (i, j) in arc))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = float(time_limit)
    status = solver.Solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return TSPSolution(cost=None, tour=None, proven_optimal=False)

    successor = {i: j for (i, j), var in arc.items() if solver.Value(var) == 1}
    tour = [0]
    while len(tour) <= n:
        tour.append(successor[tour[-1]])
        if tour[-1] == 0:
            break
    assert is_valid_tour(matrix, tour)
    return TSPSolution(
        cost=float(tour_cost(matrix, tour)),
        tour=tour,
        # CP-SAT proving optimality is its own verdict, which is all the table claims.
        proven_optimal=status == cp_model.OPTIMAL,
    )


register(PluginSolver(name="ortools:cpsat-plugin", problem="tsp", solve_fn=solve, complete=True))
```

Run `python benchmarks/bench.py --plugins` and the CP-SAT rows appear next to
np-lab's own, with `solver verdict` where it proved optimality and `none` where
its time limit cut the search short. The same solver, wrapped as
`nplab.adapters.ORToolsTSPSolver`, is what the published table uses; the plugin
route is for solvers np-lab has never heard of.

## A note on honesty

The column exists so a reader can tell a checked answer from a claimed one. If
your solver is exact, declare `complete=True` and let the table say
`solver verdict`; if it is a heuristic, leave it `False` and let it say `none`.
Both are useful rows. A row that claims more than the solver can back up is the
one thing the harness is built to prevent.
