# Public API reference

All names below can be imported directly from `nplab`. The examples in each section can be run together; the assertions
show what the calls return. Type aliases such as `Clauses`, `Edges`, and `Matrix` stand for the CNF clauses, edge lists,
and distance matrices used in the examples. See the [tutorial](tutorial.md) for a worked walkthrough and
[benchmarks](benchmarks.md) for the benchmark harness, which is not part of the top-level exports.

## `sat`

| Public name | Signature | Purpose |
| --- | --- | --- |
| `brute_force_sat` | `(clauses: Clauses) -> Assignment \| None` | Try all 2^n assignments. Returns {var: bool} or None (None means UNSAT). |
| `check_sat` | `(clauses: Clauses, assignment: Assignment) -> bool` | True if the assignment satisfies every clause. |
| `count_models` | `(clauses: Clauses) -> int` | Count satisfying assignments over all variables (#SAT), by DPLL-style splitting. |
| `dpll` | `(clauses: Clauses) -> Assignment \| None` | Use unit propagation, pure-literal elimination and Jeroslow-Wang branching to solve SAT. |
| `dpll_basic` | `(clauses: Clauses) -> Assignment \| None` | The original minimal DPLL: unit propagation only, first-literal branching. |
| `parse_dimacs` | `(text: str) -> Clauses` | Parse DIMACS CNF, validating counts and terminators when a header is present. |
| `random_ksat` | `(n: int, m: int, k: int = 3, seed: int = 0) -> Clauses` | Generate m random clauses, each sampling min(k, n) distinct variables from 1 through n. |
| `to_dimacs` | `(clauses: Clauses) -> str` | Serialize clauses to DIMACS CNF text. |
| `walksat` | `(clauses: Clauses, max_flips: int = 10000, p: float = 0.5, seed: int = 0, restarts: int = 5) -> Assignment \| None` | Search locally for a satisfying assignment; None does not prove unsatisfiability. |

```python
from nplab import (
    brute_force_sat,
    check_sat,
    count_models,
    dpll,
    dpll_basic,
    parse_dimacs,
    random_ksat,
    to_dimacs,
    walksat,
)

clauses = [[1], [-1, 2]]

assert brute_force_sat(clauses) == {1: True, 2: True}
assert check_sat(clauses, {1: True, 2: True})
assert count_models(clauses) == 1
assert dpll(clauses) == {1: True, 2: True}
assert dpll_basic(clauses) == {1: True, 2: True}
assert parse_dimacs("p cnf 2 2\n1 0\n-1 2 0\n") == clauses
assert len(random_ksat(3, 4, seed=7)) == 4
assert to_dimacs(clauses).startswith("p cnf 2 2")
assert walksat(clauses, seed=7) == {1: True, 2: True}
```

## `cdcl`

| Public name | Signature | Purpose |
| --- | --- | --- |
| `cdcl` | `(clauses: Clauses, return_stats: bool = False) -> Assignment \| tuple[Assignment \| None, dict[str, int]] \| None` | Solve a CNF formula, returning an assignment or None; request statistics with return_stats. |

```python
from nplab import (
    cdcl,
)

assert cdcl([[1], [-1, 2]]) == {1: True, 2: True}
```

## `dimacs`

| Public name | Signature | Purpose |
| --- | --- | --- |
| `dumps_dimacs_cnf` | `(clauses: Clauses) -> str` | Serialize clauses to DIMACS CNF text, header and terminating zeros included. |
| `loads_dimacs_cnf` | `(text: str) -> Clauses` | Parse DIMACS CNF text into clauses. |
| `read_dimacs_cnf` | `(source: str \| os.PathLike[str] \| IO[str]) -> Clauses` | Read a DIMACS CNF file into clauses. |
| `write_dimacs_cnf` | `(clauses: Clauses, target: str \| os.PathLike[str] \| IO[str]) -> None` | Write clauses to `target` as DIMACS CNF: a path or an open text file. |

```python
from nplab import (
    dumps_dimacs_cnf,
    loads_dimacs_cnf,
    read_dimacs_cnf,
    write_dimacs_cnf,
)

from io import StringIO

clauses = [[1], [-1, 2]]
text = "p cnf 2 2\n1 0\n-1 2 0\n"

assert dumps_dimacs_cnf(clauses) == text
assert loads_dimacs_cnf(text) == clauses
assert read_dimacs_cnf(StringIO(text)) == clauses
out = StringIO()
write_dimacs_cnf(clauses, out)
assert out.getvalue() == text
```

## `tsp`

| Public name | Signature | Purpose |
| --- | --- | --- |
| `is_valid_tour` | `(d: Matrix, tour: Sequence[int]) -> bool` | True if tour visits every city exactly once and returns to its start. |
| `mst_lower_bound` | `(d: Matrix) -> float` | Return the minimum spanning-tree weight for a symmetric distance matrix. |
| `random_euclidean` | `(n: int, seed: int = 0, size: int = 100) -> list[list[int]]` | Random symmetric distance matrix from n points in a size x size square (ints, rounded). |
| `tour_cost` | `(d: Matrix, tour: Sequence[int]) -> float` | Cost of a closed tour (list that starts and ends at the same city). |
| `tsp_brute_force` | `(d: Matrix) -> tuple[float, Tour]` | O(n!) exact. |
| `tsp_held_karp` | `(d: Matrix) -> tuple[float, Tour]` | O(n^2 2^n) exact dynamic programming. |
| `tsp_nearest_neighbor` | `(d: Matrix) -> tuple[float, Tour]` | O(n^2) heuristic. Fast, not optimal. |
| `tsp_two_opt` | `(d: Matrix, tour: Sequence[int] \| None = None) -> tuple[float, Tour]` | Improve a tour via 2-opt from a supplied tour or a nearest-neighbor start. |

```python
from nplab import (
    is_valid_tour,
    mst_lower_bound,
    random_euclidean,
    tour_cost,
    tsp_brute_force,
    tsp_held_karp,
    tsp_nearest_neighbor,
    tsp_two_opt,
)

d = [[0, 2, 3], [2, 0, 4], [3, 4, 0]]
closed_tour = [0, 1, 2, 0]

assert is_valid_tour(d, closed_tour)
assert mst_lower_bound(d) == 5
assert len(random_euclidean(3, seed=7)) == 3
assert tour_cost(d, closed_tour) == 9
assert tsp_brute_force(d)[0] == 9
assert tsp_held_karp(d)[0] == 9
assert tsp_nearest_neighbor(d)[0] == 9
assert tsp_two_opt(d, closed_tour)[0] == 9
```

## `tsplib`

| Public name | Signature | Purpose |
| --- | --- | --- |
| `TSPLIBInstance` | `(name: str, dimension: int, edge_weight_type: str, problem_type: str = 'TSP', comment: str \| None = None, edge_weight_format: str \| None = None, coords: list[tuple[float, float]] \| None = None, matrix: list[list[float]] \| None = None) -> None` | One TSPLIB instance: its header fields, and either coordinates or a matrix. |
| `dumps_tsplib` | `(instance: TSPLIBInstance) -> str` | Serialize an instance to TSPLIB text. |
| `read_tsplib` | `(source: str \| os.PathLike[str] \| IO[str]) -> TSPLIBInstance` | Read a TSPLIB file. A parse error is a `ValueError` prefixed with the file name. |
| `write_tsplib` | `(instance: TSPLIBInstance, target: str \| os.PathLike[str] \| IO[str]) -> None` | Write an instance as TSPLIB: a path or an open text file. |

```python
from nplab import (
    TSPLIBInstance,
    dumps_tsplib,
    read_tsplib,
    write_tsplib,
)

from io import StringIO

instance = TSPLIBInstance("triangle", 3, "EUC_2D", coords=[(0, 0), (3, 0), (0, 4)])
assert instance.dimension == 3
text = dumps_tsplib(instance)
assert "NODE_COORD_SECTION" in text
assert read_tsplib(StringIO(text)).coords == instance.coords
out = StringIO()
write_tsplib(instance, out)
assert out.getvalue() == text
```

## `subset_sum`

| Public name | Signature | Purpose |
| --- | --- | --- |
| `is_valid_subset` | `(nums: Sequence[int], chosen: Sequence[int], target: int) -> bool` | True if `chosen` is a sub-multiset of nums that sums to target. |
| `subset_sum_brute_force` | `(nums: Sequence[int], target: int) -> list[int] \| None` | O(2^n). |
| `subset_sum_count` | `(nums: Sequence[int], target: int) -> int` | Number of index subsets that sum to target (non-negative ints), via DP. |
| `subset_sum_dp` | `(nums: Sequence[int], target: int) -> list[int] \| None` | Find a subset by pseudo-polynomial dynamic programming in the target value. |
| `subset_sum_meet_in_middle` | `(nums: Sequence[int], target: int) -> list[int] \| None` | O(2^(n/2)). |

```python
from nplab import (
    is_valid_subset,
    subset_sum_brute_force,
    subset_sum_count,
    subset_sum_dp,
    subset_sum_meet_in_middle,
)

nums = [2, 3, 7]

assert is_valid_subset(nums, [2, 3], 5)
assert sorted(subset_sum_brute_force(nums, 5)) == [2, 3]
assert subset_sum_count([2, 2, 3], 5) == 2
assert sorted(subset_sum_dp(nums, 5)) == [2, 3]
assert sorted(subset_sum_meet_in_middle(nums, 5)) == [2, 3]
```

## `knapsack`

| Public name | Signature | Purpose |
| --- | --- | --- |
| `is_valid_knapsack` | `(items: Sequence[Item], capacity: int, chosen: Sequence[int]) -> bool` | Check that the distinct chosen indices fit in the given capacity. |
| `knapsack_brute_force` | `(items: Sequence[Item], capacity: int) -> tuple[int, list[int]]` | O(2^n) exact. |
| `knapsack_dp` | `(items: Sequence[Item], capacity: int) -> tuple[int, list[int]]` | Solve exactly with pseudo-polynomial dynamic programming in the capacity. |
| `knapsack_greedy` | `(items: Sequence[Item], capacity: int) -> tuple[int, list[int]]` | Compare a ratio-ordered selection with the best single item; this is a heuristic. |

```python
from nplab import (
    is_valid_knapsack,
    knapsack_brute_force,
    knapsack_dp,
    knapsack_greedy,
)

items = [(2, 3), (3, 5), (4, 6)]  # (weight, value)

assert is_valid_knapsack(items, 5, [0, 1])
assert knapsack_brute_force(items, 5)[0] == 8
assert knapsack_dp(items, 5)[0] == 8
assert knapsack_greedy(items, 5)[0] == 8
```

## `graph`

| Public name | Signature | Purpose |
| --- | --- | --- |
| `chromatic_number` | `(n: int, edges: Edges) -> int` | Return the minimum number of colors; the exact search is exponential. |
| `complement_edges` | `(n: int, edges: Edges) -> list[tuple[int, int]]` | Edges of the complement graph (no self-loops). |
| `graph_coloring` | `(n: int, edges: Edges, k: int) -> list[int] \| None` | Backtracking k-coloring. Returns a list of colors (0..k-1) or None. |
| `hamiltonian_cycle` | `(n: int, edges: Edges) -> list[int] \| None` | Find a Hamiltonian cycle by exact backtracking, or return None. |
| `is_hamiltonian_cycle` | `(n: int, edges: Edges, cycle: Sequence[int]) -> bool` | Check whether the closed cycle visits each vertex once and follows graph edges. |
| `is_independent_set` | `(edges: Edges, indep: Sequence[int]) -> bool` | True if no edge has both endpoints in `indep`. |
| `is_proper_coloring` | `(edges: Edges, colors: Sequence[int]) -> bool` | Check that every edge joins vertices with different colors. |
| `is_vertex_cover` | `(edges: Edges, cover: Sequence[int]) -> bool` | Check that every edge has at least one endpoint in the cover. |
| `max_clique` | `(n: int, edges: Edges) -> list[int]` | Maximum clique with Bron-Kerbosch and pivoting. Returns a sorted list. |
| `max_clique_brute_force` | `(n: int, edges: Edges) -> list[int]` | O(2^n) exact maximum clique, for cross-checking. |
| `max_independent_set` | `(n: int, edges: Edges) -> list[int]` | Find a maximum independent set as a maximum clique of the complement. |
| `max_independent_set_brute_force` | `(n: int, edges: Edges) -> list[int]` | O(2^n) exact maximum independent set, for cross-checking. |
| `vertex_cover_2approx` | `(n: int, edges: Edges) -> list[int]` | Find a vertex cover within twice the minimum size via a maximal matching. |
| `vertex_cover_brute_force` | `(n: int, edges: Edges) -> list[int] \| None` | Find a minimum vertex cover by exhaustive search. |

```python
from nplab import (
    chromatic_number,
    complement_edges,
    graph_coloring,
    hamiltonian_cycle,
    is_hamiltonian_cycle,
    is_independent_set,
    is_proper_coloring,
    is_vertex_cover,
    max_clique,
    max_clique_brute_force,
    max_independent_set,
    max_independent_set_brute_force,
    vertex_cover_2approx,
    vertex_cover_brute_force,
)

path = [(0, 1), (1, 2)]
triangle = [*path, (0, 2)]

assert chromatic_number(3, triangle) == 3
assert complement_edges(3, path) == [(0, 2)]
colors = graph_coloring(3, path, 2)
assert colors is not None and colors[0] == colors[2] != colors[1]
cycle = hamiltonian_cycle(3, triangle)
assert cycle is not None and cycle[0] == cycle[-1]
assert is_hamiltonian_cycle(3, triangle, [0, 1, 2, 0])
assert is_independent_set(path, [0, 2])
assert is_proper_coloring(path, [0, 1, 0])
assert is_vertex_cover(path, [1])
assert max_clique(3, triangle) == [0, 1, 2]
assert max_clique_brute_force(3, triangle) == [0, 1, 2]
assert max_independent_set(3, path) == [0, 2]
assert max_independent_set_brute_force(3, path) == [0, 2]
assert is_vertex_cover(path, vertex_cover_2approx(3, path))
assert vertex_cover_brute_force(3, path) == [1]
```

## `set_cover`

| Public name | Signature | Purpose |
| --- | --- | --- |
| `greedy_approx_bound` | `(universe_size: int, subsets: Sequence[Sequence[int]]) -> float` | Return the logarithmic approximation guarantee when a cover exists. |
| `is_set_cover` | `(universe_size: int, subsets: Sequence[Sequence[int]], chosen: Sequence[int]) -> bool` | True if the chosen subset indices cover every element of the universe. |
| `set_cover_brute_force` | `(universe_size: int, subsets: Sequence[Sequence[int]]) -> list[int] \| None` | Find a minimum set cover by exhaustive search, or return None if no cover exists. |
| `set_cover_greedy` | `(universe_size: int, subsets: Sequence[Sequence[int]]) -> list[int] \| None` | Choose the subset covering the most uncovered elements at each step. |

```python
from nplab import (
    greedy_approx_bound,
    is_set_cover,
    set_cover_brute_force,
    set_cover_greedy,
)

subsets = [[0], [1], [0, 1]]

assert greedy_approx_bound(2, subsets) > 1
assert is_set_cover(2, subsets, [2])
assert set_cover_brute_force(2, subsets) == [2]
assert set_cover_greedy(2, subsets) == [2]
```

## `reductions`

| Public name | Signature | Purpose |
| --- | --- | --- |
| `cover_iff_independent` | `(n: int, edges: Edges, cover: Sequence[int]) -> bool` | Check that a cover and the independent set formed by its complement agree. |
| `independent_set_complement` | `(n: int, edges: Edges, indep: Sequence[int]) -> list[int]` | Return the vertices outside the independent set. |
| `sat3_to_independent_set` | `(clauses: Clauses) -> tuple[int, list[tuple[int, int]], int]` | The classic 3-SAT -> independent set reduction. |
| `sat3_to_subset_sum` | `(clauses: Clauses) -> tuple[list[int], int, list[tuple[int, int]]]` | The base-10 3-SAT -> subset sum reduction; returns the numbers, the target and the index pair for each variable. |
| `sat_to_3sat` | `(clauses: Clauses) -> Clauses` | Rewrite any CNF with exactly three literals per clause, adding fresh variables for long clauses. |
| `vertex_cover_complement` | `(n: int, edges: Edges, cover: Sequence[int]) -> list[int]` | Return the vertices outside the cover; these form an independent set for a valid cover. |

```python
from nplab import (
    cover_iff_independent,
    independent_set_complement,
    sat3_to_independent_set,
    sat3_to_subset_sum,
    sat_to_3sat,
    vertex_cover_complement,
)

path = [(0, 1), (1, 2)]

assert cover_iff_independent(3, path, [1])
assert independent_set_complement(3, path, [0, 2]) == [1]
n, edges, target = sat3_to_independent_set([[1, 2, 3]])
assert (n, len(edges), target) == (3, 3, 1)
assert sat_to_3sat([[1, 2, 3, 4]]) == [[1, 2, 5], [-5, 3, 4]]
numbers, total, pairs = sat3_to_subset_sum([[1, 2, 3]])
assert (total, pairs) == (1113, [(0, 1), (2, 3), (4, 5)])
assert vertex_cover_complement(3, path, [1]) == [0, 2]
```

## `families`

| Public name | Signature | Purpose |
| --- | --- | --- |
| `random_graph` | `(n: int, p: float, seed: int = 0) -> tuple[int, Edges]` | Generate an undirected graph with each possible edge included independently with probability p. |

```python
from nplab import (
    random_graph,
)

assert random_graph(3, 1.0, seed=7) == (3, [(0, 1), (0, 2), (1, 2)])
```

## `research`

The research bench lives in `nplab.research` rather than the top-level package,
so these names are imported from there. [docs/research.md](research.md) is the
tour; this is the index.

| Public name | Signature | Purpose |
| --- | --- | --- |
| `generate` | `(family: str, size: int, seed: int = 0) -> Instance` | One instance of a hard family, deterministic in the seed. |
| `FAMILIES` | `dict[str, Family]` | The families, their sizes and what each one is for. |
| `attack` | `(candidate, *, name=None, families=None, seeds=(0, 1, 2), max_seconds=2.0, max_size=None, cross_check=True, stop_on_failure=False) -> AttackReport` | Run a candidate over the families, check every answer, fit the growth. |
| `run_instance` | `(candidate, instance, *, cross_check=True, timeout=None) -> Trial` | One run of a candidate on one instance, with the answer checked. |
| `cdcl_candidate` | `(clauses: Clauses) -> tuple[Assignment \| None, float]` | np-lab's CDCL as a candidate, reporting decisions plus conflicts as work. |
| `counting_candidate` | `(solver) -> Candidate` | Wrap a solver so its work is clause-list traversals rather than seconds. |
| `reproduce` | `(family: str, size: int, seed: int = 0) -> str` | The DIMACS text of one instance. |
| `fit_scaling` | `(sizes: list[int], work: list[float], margin: float = 1.5) -> ScalingFit` | Fit polynomial against exponential growth and report both residuals. |
| `extrapolate` | `(fit: ScalingFit, size: int) -> dict[str, float]` | What each fitted model predicts at an unmeasured size. |
| `minimize` | `(tt: int, n: int, max_size: int = 6) -> MinimizationResult` | Exact circuit complexity over the full binary basis. |
| `find_circuit` | `(tt: int, n: int, size: int) -> Circuit \| None` | A circuit with exactly that many gates, or a proof there is none. |
| `all_complexities` | `(n: int, max_size: int) -> dict[int, int]` | Exact complexity of every n-input function up to a size, by independent search. |
| `truth_table` | `(f, n: int) -> int` | Truth table of a Python function of n bits. |
| `to_cnf` | `(circuit: Circuit, output_value: bool = True) -> tuple[Clauses, list[int]]` | Tseitin transform: the circuit-to-CNF step inside Cook-Levin. |
| `shannon_lower_bound` | `(n: int) -> int` | A size some n-input function must exceed, by counting. |
| `check_refutation` | `(clauses: Clauses, proof) -> list[frozenset[int]]` | Check a resolution proof step by step; raises on the first wrong step. |
| `refute_bounded_width` | `(clauses, width, max_clauses=40_000, max_resolutions=2_000_000)` | Search for a refutation whose derived clauses stay narrow. |
| `min_refutation_width` | `(clauses, max_width=8, ...) -> int \| None` | The smallest width that suffices, or None. |
| `treelike_refutation` | `(clauses, max_leaves=1_000_000) -> TreeRefutation \| None` | A checked tree-like refutation from a DPLL search tree. |
| `review` | `(answers: dict[str, bool \| None]) -> Review` | Hold a proof sketch up against the three barriers. |
| `questions` | `() -> list[tuple[str, Question]]` | Every checklist question with the barrier it belongs to. |

```python
from nplab.research import attack, cdcl_candidate, generate, minimize, treelike_refutation

instance = generate("pigeonhole", 3, seed=0)
assert instance.expected is False

report = attack(cdcl_candidate, families=["pigeonhole"], max_size=5, seeds=(0,))
assert report.failures == []

assert minimize(0xE8, 3).size == 4  # majority on three inputs
assert treelike_refutation(instance.clauses) is not None
```
