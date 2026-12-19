# Interoperability: handing an instance to another tool and getting it back

np-lab speaks the two formats the field already uses, so an instance does not
have to be rebuilt to compare solvers: **DIMACS CNF** for SAT, **TSPLIB** for
the travelling salesman. Both pairs are plain functions on a path or an open
text file, both round-trip without loss, and every example below is the real
output of `python examples/04_interop.py`.

## DIMACS CNF

`read_dimacs_cnf` / `write_dimacs_cnf` (and the text pair `loads_dimacs_cnf` /
`dumps_dimacs_cnf`) read and write the format SAT solvers exchange: a
`p cnf <variables> <clauses>` header, `c` comment lines, one clause per line as
non-zero literals terminated by `0`.

```python
from nplab import dpll, read_dimacs_cnf, write_dimacs_cnf

clauses = [[1, 2], [-1, 3], [-2, -3], [1]]
write_dimacs_cnf(clauses, "example.cnf")
restored = read_dimacs_cnf("example.cnf")     # same list of clauses
dpll(restored)
```

What gets written, and what comes back:

```
p cnf 3 4
1 2 0
-1 3 0
-2 -3 0
1 0
same clauses back: True
DPLL: {1: True, 2: False, 3: True}
```

A header is checked, not trusted: a literal beyond the declared variable count,
a clause with no terminating `0`, a clause count that disagrees with the header,
or a malformed header raises `ValueError` naming the line, and a file-level read
prefixes the file name. Files without a header still parse, which is what older
instances in the wild look like.

This is the same text `parse_dimacs` and `to_dimacs` always produced, so a file
written here opens in any DIMACS reader, and `python -m nplab sat example.cnf`
solves it from the command line.

## TSPLIB

`read_tsplib` / `write_tsplib` work with `TSPLIBInstance`, which holds either
coordinates or a distance matrix, and `distance_matrix()` returns the full
matrix every TSP solver in the package takes.

Supported subset, stated plainly because TSPLIB is much larger than this:

| Field | Supported |
| --- | --- |
| `TYPE` | `TSP`, `ATSP` |
| `EDGE_WEIGHT_TYPE` | `EUC_2D`, `CEIL_2D`, `GEO`, `ATT`, `EUC_3D`, `MAN_2D`, `MAX_2D`, `EXPLICIT` |
| `EDGE_WEIGHT_FORMAT` | `FULL_MATRIX`, `UPPER_ROW`, `LOWER_ROW`, `UPPER_DIAG_ROW`, `LOWER_DIAG_ROW`, `UPPER_COL`, `LOWER_COL`, `UPPER_DIAG_COL`, `LOWER_DIAG_COL` |

Anything else (`XRAY1`, sparse explicit formats) raises a
`ValueError` that names the supported set. Guessing a distance function would
silently change the instance, which is worse than refusing it.

For triangular inputs, the reader mirrors weights and uses a zero diagonal
unless the format includes it. A wrong weight count names the
`EDGE_WEIGHT_SECTION` line and the declared format. Explicit weights are
written as `FULL_MATRIX`, even when read from a triangular input.

Writing a matrix:

```python
from nplab import TSPLIBInstance, read_tsplib, tsp_held_karp, write_tsplib

matrix = [[0, 10, 15, 20], [10, 0, 35, 25], [15, 35, 0, 30], [20, 25, 30, 0]]
instance = TSPLIBInstance.from_matrix(matrix, name="four-cities")
write_tsplib(instance, "four.tsp")
restored = read_tsplib("four.tsp")
tsp_held_karp(restored.distance_matrix())
```

The file and what comes back from it:

```
NAME: four-cities
TYPE: TSP
DIMENSION: 4
EDGE_WEIGHT_TYPE: EXPLICIT
EDGE_WEIGHT_FORMAT: FULL_MATRIX
EDGE_WEIGHT_SECTION
0 10 15 20
10 0 35 25
15 35 0 30
20 25 30 0
EOF
same matrix back: True
optimal tour: (80, [0, 2, 3, 1, 0])
```

A symmetric matrix is written as `TYPE: TSP`, an asymmetric one as `TYPE: ATSP`,
so a reader knows whether it may assume symmetry.

Reading a coordinate file written by another tool, and solving it:

```python
import io
from nplab import read_tsplib, tsp_held_karp

points = read_tsplib(io.StringIO("""NAME: square
TYPE: TSP
DIMENSION: 4
EDGE_WEIGHT_TYPE: EUC_2D
NODE_COORD_SECTION
1 0 0
2 0 3
3 4 0
4 4 3
EOF
"""))
tsp_held_karp(points.distance_matrix())
```

```
coordinates: [(0.0, 0.0), (0.0, 3.0), (4.0, 0.0), (4.0, 3.0)]
distances: [[0, 3, 4, 5], [3, 0, 5, 4], [4, 5, 0, 3], [5, 4, 3, 0]]
optimal tour: (14, [0, 2, 3, 1, 0])
```

Distances from coordinates use TSPLIB's own rounding: `nint(sqrt(dx^2 + dy^2))`
for `EUC_2D`, which rounds half up, and `ceil` for `CEIL_2D`. Python's `round`
rounds half to even and would disagree with other TSPLIB readers on exactly the
half-way cases.

For `GEO`, coordinate rows contain latitude and longitude in degrees and
minutes. For example, `12.30` means 12 degrees and 30 minutes. Distances
use the [TSPLIB geographic distance formula](https://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/tsp/TSPFAQ.html)
in integer kilometres. Writing a `GEO` instance preserves the coordinate format.

For `ATT`, the pseudo-Euclidean distance is
`rij = sqrt((xd^2 + yd^2) / 10)`, `tij = nint(rij)`, and `dij = tij + 1` when
`tij < rij`, otherwise `tij`. The `nint` rounding matches the `EUC_2D` rule.
Writing an `ATT` instance preserves the coordinate format.

For `EUC_3D`, coordinate rows are `<id> <x> <y> <z>` and distances are
`nint(sqrt(xd^2 + yd^2 + zd^2))`. For `MAN_2D` the distance is
`nint(|xd| + |yd|)`, and for `MAX_2D` it is `max(nint(|xd|), nint(|yd|))`.
All three use the same `nint` rounding as `EUC_2D`, and writing preserves the
coordinate rows.

## Comparing against the solvers people already use

`nplab.adapters` wraps two of them behind the same interface np-lab's own
solvers use (`name`, `max_size`, `solve`), so the benchmark harness times them
identically and the results table puts them in the same columns:

```python
from nplab.adapters import ORToolsTSPSolver, PySATSolver

PySATSolver("minisat22").solve(clauses)      # SATSolution(satisfiable, model, proven)
ORToolsTSPSolver(time_limit=10).solve(matrix)  # TSPSolution(cost, tour, proven_optimal)
```

Neither library is vendored: the adapter imports the installed package when you
create one, and a missing dependency raises `MissingDependency` (an
`ImportError`) naming the install command. `pip install np-hard-lab[adapters]`
installs both. The published comparison is in [benchmarks.md](benchmarks.md).

The OR-tools adapter needs integer edge weights because CP-SAT works in
integers, and it refuses a fractional matrix rather than rounding it: rounding
would change the problem and any "proven optimal" claim with it.

## What this is not

- Not a full TSPLIB implementation: the table above is the whole of it.
- Not a DIMACS parser for the competition's other encodings (DIMACS graph
  colouring, MAX-SAT with soft clauses). CNF only.
- Not a converter between problem families. Reductions between SAT, vertex
  cover, independent set and clique live in `nplab.reductions`; formats here
  are files, not transformations.
