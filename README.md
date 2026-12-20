# np-lab

[![tests](https://github.com/simomistralii/np-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/simomistralii/np-lab/actions)

A small, tested Python lab for **NP-hard problems** (SAT, TSP, subset sum, knapsack, vertex cover, clique, independent set, coloring, Hamiltonian cycle, set cover): several solvers per problem, reductions between problems, benchmarks, and charts that show where brute force breaks and what smarter algorithms buy you.

> **np-lab does not solve P vs NP.** It is an open problem (Clay Millennium Prize, 1 million USD). This repo shows *why* it is hard, with code you can run.

New and small: [IMPACT.md](IMPACT.md) records what the project has measured so far, including what it has not achieved.

Install: `pip install np-hard-lab` (the import name is `nplab`; the name `np-lab` is blocked on PyPI because it is too similar to an existing project). `pip install "np-hard-lab[adapters]"` adds the optional PySAT and OR-tools adapters used for the published comparison.

New here? [docs/tutorial.md](docs/tutorial.md) is a twenty-minute walkthrough: one instance, two solvers, the two interchange formats and the benchmark table, with every command and its real output. The [API reference](docs/api.md) lists the public signatures and runnable examples.

## P vs NP in one minute

- **P**: problems a computer can *solve* in polynomial time (sorting, shortest path).
- **NP**: problems where a proposed answer can be *checked* in polynomial time (Sudoku, SAT, TSP, subset sum).
- Every P problem is in NP. The open question: is every NP problem also in P? That is, does "easy to check" imply "easy to solve"?
- **NP-hard** problems are at least as hard as everything in NP. Solve one in polynomial time and you solve all of NP. Nobody knows how, and most researchers believe it is impossible (P != NP), but nobody has a proof.
- If P = NP, much of modern cryptography would fail. That is also why searching a Bitcoin key range is a brute force job.

## Problems and solvers

| Problem | Solver | Time | Exact? |
|---|---|---|---|
| 3-SAT / SAT | `brute_force_sat` | O(2^n) | yes |
| | `dpll` (unit propagation + pure-literal elimination + Jeroslow-Wang branching) | worst case exponential, far faster in practice | yes |
| | `cdcl` (first-UIP clause learning, watched literals, restarts, clause deletion; pure Python) | worst case exponential | yes |
| | `dpll_basic` (unit propagation only, kept for comparison) | worst case exponential | yes |
| | `walksat` (local search) | incomplete, can miss solutions | no, can fail on SAT; never wrong when it answers |
| | `count_models` (#SAT) | exponential | yes |
| TSP | `tsp_brute_force` | O(n!) | yes |
| | `tsp_held_karp` (dynamic programming) | O(n^2 2^n) | yes |
| | `tsp_nearest_neighbor` | O(n^2) | no, heuristic |
| | `tsp_two_opt` (local search) | O(n^2) per pass | no, heuristic |
| Subset sum | `subset_sum_brute_force` | O(2^n) | yes |
| | `subset_sum_meet_in_middle` | O(2^(n/2)) | yes |
| | `subset_sum_dp` | O(n * target), pseudo-polynomial | yes |
| | `subset_sum_count` (counts solutions) | pseudo-polynomial | yes |
| Knapsack | `knapsack_brute_force` | O(2^n) | yes |
| | `knapsack_dp` | O(n * capacity), pseudo-polynomial | yes |
| | `knapsack_greedy` | O(n log n) | no, at least 1/2 of optimum |
| Vertex cover | `vertex_cover_brute_force` | O(2^n) | yes |
| | `vertex_cover_2approx` | O(edges) | no, at most 2x optimum |
| Clique | `max_clique` (Bron-Kerbosch) / `max_clique_brute_force` | exponential | yes |
| Coloring | `graph_coloring`, `chromatic_number` (backtracking) | exponential | yes |
| Independent set | `max_independent_set` (clique on the complement) | exponential | yes |
| Hamiltonian cycle | `hamiltonian_cycle` (backtracking) | exponential | yes |
| Set cover | `set_cover_brute_force` | O(2^m) | yes |
| | `set_cover_greedy` | O(m * n) | no, within ln(n)+1 of optimum |

Note on subset sum and knapsack DP: they are fast only when the numbers are small. Their running time depends on the *value* of the target or capacity, not the bit length of the input, so they are pseudo-polynomial and do not put the problem in P.

Reductions between problems (vertex cover <-> independent set, 3-SAT -> independent set) live in `nplab.reductions`, with tests that the answer is preserved. See [docs/reductions.md](docs/reductions.md).

## Structured instance families

`nplab.families` has instances with provable answers, which behave unlike random ones: `pigeonhole(h)` (always UNSAT, hard for resolution-based solvers), `xor_chain(n)`, `planted_ksat(n, m)` (SAT by construction), and path, cycle, complete, complete bipartite, grid and Petersen graphs with known chromatic number, independence number and Hamiltonicity. `random_graph(n, p, seed)` covers the other case: G(n, p) instances with no known answer, deterministic for a given seed, for experiments and for cross-checking solvers against each other. `python benchmarks/families_benchmark.py` cross-checks every solver on them. Honest note: `cdcl` is a pure-Python CDCL (watched literals, Luby restarts, LBD-based clause deletion). It is complete and cross-checked against brute force and `dpll`, but it is still exponential in the worst case (pigeonhole needs exponentially long resolution proofs) and far slower than compiled solvers such as MiniSat or CaDiCaL.

## Interoperability: DIMACS CNF and TSPLIB

Instances are not locked inside the package. `read_dimacs_cnf` / `write_dimacs_cnf`
read and write DIMACS CNF from a path or an open file; `read_tsplib` /
`write_tsplib` and `TSPLIBInstance` read and write TSPLIB (`EUC_2D`, `CEIL_2D`,
`GEO`, `ATT`, `EUC_3D`, `MAN_2D`, `MAX_2D`, and `EXPLICIT`). Explicit weights
can be read as full matrices or in all eight triangular row and column
formats, including `UPPER_DIAG_ROW` (see [Interoperability](docs/interop.md)). Writing explicit weights
uses `FULL_MATRIX` and preserves every distance.

```python
from nplab import TSPLIBInstance, dpll, read_dimacs_cnf, read_tsplib, tsp_held_karp, write_dimacs_cnf

clauses = read_dimacs_cnf("instance.cnf")            # from another SAT tool
write_dimacs_cnf(clauses, "copy.cnf")                # back out again
dpll(clauses)

instance = read_tsplib("berlin52.tsp")               # from TSPLIB
tsp_held_karp(instance.distance_matrix())            # every TSP solver takes the matrix
write_tsplib(TSPLIBInstance.from_matrix([[0, 1], [1, 0]]), "two-cities.tsp")
```

Unsupported TSPLIB types (`XRAY1`, sparse explicit formats) raise instead of
guessing a distance function. [docs/interop.md](docs/interop.md) shows a real
round trip for each format.

## Comparing against the solvers people already use

`nplab.adapters` wraps PySAT (SAT) and OR-tools CP-SAT (TSP) behind the same
interface np-lab's own solvers use, so the benchmark harness times them on equal
terms. Neither library is vendored: install them with
`pip install "np-hard-lab[adapters]"`, and a missing dependency raises
`MissingDependency` naming the install command instead of failing somewhere deep
in an import.

```python
from nplab.adapters import ORToolsTSPSolver, PySATSolver

PySATSolver("minisat22").solve(clauses)          # SATSolution(satisfiable, model, proven)
ORToolsTSPSolver(time_limit=10).solve(matrix)    # TSPSolution(cost, tour, proven_optimal)
```

The published comparison, with every cell reproducible by one command, is
[docs/benchmarks.md](docs/benchmarks.md): np-lab's solvers against MiniSat 2.2,
Glucose 4 and CP-SAT on random 3-SAT, pigeonhole and Euclidean TSP instances,
with a column that says what backs each answer: a checked satisfying
assignment, a solver's own verdict, or nothing.
Headline from that table: on pigeonhole PHP(8,7) np-lab's pure-Python DPLL takes
0.19 s against MiniSat's 0.02 s, and on a 50-city Euclidean tour 2-opt lands
about 2% above the best tour CP-SAT can find.

## Bring your own solver

The comparison is open: a solver np-lab has never heard of can be dropped into
the same table, on the same instances, with the same timing and the same
evidence column. Register one in a few lines, or ship a package with an
`nplab.solvers` entry point, and run `python benchmarks/bench.py --plugins`.
[docs/plugins.md](docs/plugins.md) has the contract, the worked example of
wrapping OR-tools CP-SAT from scratch, and the list of what the harness checks
before it will call an answer verified.

## Examples

Runnable scripts and notebooks are in [examples/](examples/): `01_sat_tour.py`, `02_graph_problems_and_reductions.py`, `03_tsp_and_ml.py`, `04_interop.py`, `tour.ipynb`, `tutorial.ipynb` (the notebook version of [docs/tutorial.md](docs/tutorial.md)). The tests run all of them.

## Common misconceptions

- **"A fast heuristic means P = NP."** No. Worst-case complexity is about all instances; a heuristic that is fast or usually right (WalkSAT, 2-opt, a learned model) is not a polynomial exact algorithm.
- **"The subset-sum DP is polynomial."** It is pseudo-polynomial: O(n * target) is exponential in the *bit length* of the target. Subset sum stays NP-complete.
- **"An approximation solves the problem."** The vertex cover 2-approximation never returns the wrong kind of answer, but it is not exact; a 2x answer is not the optimum.
- **"NP-hard means unsolvable."** It means no known polynomial algorithm. Small and structured instances solve fine, as this repo shows.
- **"AI changes complexity classes."** A learned model that picks a solver or ranks edges is a heuristic. It does not change what is computable or any worst-case bound.
- **"WalkSAT proving UNSAT."** It cannot. `None` from `walksat` means "found nothing in the flip budget", never "unsatisfiable".

More depth: [docs/p-vs-np.md](docs/p-vs-np.md), [docs/algorithms.md](docs/algorithms.md).

## v0.3: AI-assisted solvers (`nplab.ml`)

Two small learned components, pure numpy (`pip install "np-hard-lab[ml]"`), each compared against honest baselines on held-out instances. **They do not change what is computable.** The exact solvers are still exponential in the worst case, and a learned model that picks a solver or ranks edges is a heuristic, not a proof of anything about P vs NP.

**Learned SAT solver selection.** An MLP looks at cheap features of a formula (size, clause/variable ratio, clause lengths, literal balance) and chooses between DPLL and WalkSAT-then-DPLL. Correctness never depends on the model: SAT answers are verified and UNSAT only comes from complete DPLL. Cost is counted in deterministic steps (search nodes, flips), not seconds.

```python
from nplab.ml import SolverSelector
sel = SolverSelector().fit()
assignment, strategy, steps = sel.solve(clauses)
```

**Learned TSP edge scoring.** An MLP trained on tiny instances (optimal tours via Held-Karp) predicts which edges belong in an optimal tour; tours are built greedily from those scores, optionally polished with 2-opt. The baseline that matters is plain greedy-edge (shortest edges first).

```python
from nplab.ml import LearnedTSP
m = LearnedTSP().fit()
cost, tour = m.solve(dist_matrix, polish=True)
```

### Results (`python benchmarks/ai_benchmark.py`, held-out instances, default seeds)

Learned SAT selector, random 3/4-SAT with 10-28 variables:

| strategy | total steps |
|---|---|
| always DPLL | 4650 |
| always WalkSAT (DPLL fallback) | 35644 |
| learned selector | 4616 |
| oracle (best per instance) | 3467 |

The selector picks the cheapest strategy on 89% of formulas, but beats always-DPLL by only about 1% in total steps on these small instances. It clearly avoids the costly WalkSAT-then-fallback path on unsatisfiable formulas; there is little else to gain at this size.

Learned TSP (mean excess over optimal for n=10, 12; over the MST lower bound for n=40, so the n=40 gaps overstate the true gap):

| n | nearest neighbor | greedy edge | learned | 2-opt | learned + 2-opt |
|---|---|---|---|---|---|
| 10 | 10.3% | 7.6% | 8.0% | 0.9% | 0.6% |
| 12 | 11.7% | 8.6% | 8.4% | 0.9% | 0.7% |
| 40 | 47.4% | 37.5% | 44.3% | 27.0% | 26.4% |

Reading this plainly: the learned scorer roughly ties greedy-edge at the sizes it was trained near, and is worse at n=40, where it generalizes badly (trained on n=8 to 11). 2-opt polish does most of the work; starting 2-opt from the learned tour helps only slightly. A fair summary is "works, valid tours, not better than classics yet".

Every claim above is backed by tests (`tests/test_ml_sat.py`, `tests/test_ml_tsp.py`: answers always correct even if the model is forced wrong, tours always valid, never below the optimum or the MST bound, deterministic training) and the benchmark exits non-zero on any correctness failure.

## Usage

```python
from nplab import (
    dpll, tsp_held_karp, subset_sum_meet_in_middle,
    set_cover_greedy, max_independent_set, hamiltonian_cycle,
    sat3_to_independent_set,
)

dpll([[1, 2], [-1, 2], [-2, 3]])          # {1: True, 2: True, 3: True}
tsp_held_karp([[0, 1, 2], [1, 0, 1], [2, 1, 0]])   # (4, [0, 2, 1, 0])
subset_sum_meet_in_middle([3, 34, 4, 12, 5, 2], 9)  # [4, 5]
set_cover_greedy(4, [[0, 1], [2, 3], [1, 2]])      # [0, 1] (indices of chosen subsets)
max_independent_set(4, [(0, 1), (1, 2), (2, 3)])  # [0, 2]
hamiltonian_cycle(3, [(0, 1), (1, 2), (2, 0)])    # [0, 1, 2, 0]
sat3_to_independent_set([[1, 2, 3], [-1, 2, -3]])  # (n, edges, k): satisfiable iff graph has an independent set of size k
```

Command line:

```bash
python -m nplab sat problem.cnf              # DPLL on a DIMACS file (add --local-search for WalkSAT)
python -m nplab tsp --n 12 --seed 3          # nearest neighbor vs 2-opt vs optimal
python -m nplab subset-sum 3 34 4 12 5 2 --target 9
python -m nplab knapsack --capacity 10 5:10 4:40 6:30        # items are weight:value
python -m nplab vertex-cover --n 4 --edges "0-1,1-2,2-3,3-0" # minimum vertex cover
python -m nplab independent-set --n 5 --edges "0-1,1-2,2-3"  # maximum independent set
python -m nplab clique --n 4 --edges "0-1,1-2,2-0" --k 3     # is there a triangle?
python -m nplab coloring --n 4 --edges "0-1,1-2,2-3,3-0" --k 2
python -m nplab hamiltonian --n 4 --edges "0-1,1-2,2-3,3-0"
python -m nplab set-cover --universe 3 --subset "0,1" --subset "1,2" --subset "2"
python -m nplab reductions sat3-is problem.cnf               # 3-SAT instance as an independent set instance
python -m nplab --version
```

Every subcommand exits 0 when it found a solution and 1 when there is none (`sat` and `subset-sum` already did; `--k` turns `vertex-cover`, `independent-set` and `clique` into decision questions). A malformed or unreadable input prints one `error: ...` line and exits 2.

Requires Python 3.10+ (the tested CI matrix: 3.10 to 3.14).

SAT uses DIMACS-style clauses: `3` is x3, `-3` is NOT x3.

### JSON output

Pass `--json` before or after any command to get one result object. For example,
`python -m nplab subset-sum 2 3 --target 5 --json` reports the selected subset.
To extract a tour cost and the solver that produced it:

```sh
python -m nplab tsp --n 8 --json | jq '{solver, objective}'
```

Each result includes `problem`, `status`, `solver`, `answer`, `objective` and
`elapsed_s`. Missing answers or objectives are `null`. SAT uses signed literals
and distinguishes `UNKNOWN` from `UNSAT`. Heuristic results include an
`evidence` field disclaiming optimality. For a random TSP instance without
`--solver`, JSON mode returns one tour (Held-Karp up to 15 cities, otherwise
2-opt). Text mode still prints the comparison. Exit codes are unchanged.

## Tests and benchmarks

```bash
pip install -e ".[dev]"
pytest -q                      # solvers cross-checked against each other, Hypothesis property tests, golden tests, edge cases
pytest -q --cov=nplab          # with coverage (CI reports term-missing)
ruff check nplab tests benchmarks   # lint (runs in CI)
mypy nplab                          # type check (runs in CI)
python benchmarks/run.py       # regenerates the charts in docs/
python benchmarks/families_benchmark.py   # structured SAT families, cross-checked
python benchmarks/verify.py    # backtest: exact solvers agree, solutions are valid, heuristics stay in bounds
python benchmarks/ai_benchmark.py   # learned components vs classical baselines (add --quick for a fast run)
python benchmarks/bench.py     # regenerates docs/benchmarks.md: instances, solvers, times, proofs (--quick for a few seconds)
```

CI runs all of this on Python 3.10 to 3.14, plus a separate job on 3.12 that installs the optional adapters and runs their tests.

`benchmarks/verify.py` runs every solver on hundreds of random instances and fails if exact solvers disagree, a returned solution is invalid, a heuristic beats the true optimum, a proven approximation bound (2x for vertex cover, 1/2 for knapsack greedy, ln(n)+1 for set cover greedy) is broken, or the 3-SAT to independent set reduction changes the answer. It also runs in CI. On 100 instances per problem, nearest neighbor averages about 6% above optimal on small random TSP, and 2-opt about 0.1%. These are small instances, so treat them as sanity checks, not a study.

## Results

Log-scale runtime vs size (each solver stops once a run takes over 2 seconds).

![SAT](docs/1-sat.png)
![TSP](docs/2-tsp.png)
![Subset sum](docs/3-subset_sum.png)

What the charts show: exact brute force hits a wall at roughly 20 variables, 10 cities or 30 numbers. DPLL, Held-Karp and meet-in-the-middle push that wall out, but they are still exponential, so they hit a wall too. The nearest neighbor heuristic scales easily but gives up optimality. Timings depend on your machine.

## Development

```bash
pip install -e ".[dev]"
pre-commit install            # ruff, mypy and hygiene hooks on each commit
python -m build && twine check dist/*   # packaging check; published on PyPI as `np-hard-lab`
```

CI runs lint, types, tests with coverage (the summary appears on each run's page), the benchmarks and a package build on Python 3.10 to 3.13, and the adapter tests on 3.12.

## Contributing

Issues and pull requests are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) lists the checks CI runs, how to report a bug and how to propose a change; [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) applies to every space this project uses. Open issues labelled `good first issue` are scoped for a first contribution.

## License

MIT. See [LICENSE](LICENSE).
