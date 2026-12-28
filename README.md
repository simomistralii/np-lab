**A workbench for attacking P vs NP, and for refuting the attacks that do not work.** Exact solvers for ten NP-hard problems, hard instances with known answers, and benchmarks that say what backs every result: for researchers, students and engineers who want to test a claim about hardness instead of asserting one.

```bash
pip install np-hard-lab          # import name: nplab
```

**Euclidean TSP, 30 cities, seed 0**: np-lab's 2-opt finds a tour of cost 471 in 0.008 s, and OR-tools CP-SAT reports 449 as optimal, so np-lab lands 4.9% above it. That is one of the 78 rows in the [published table](docs/benchmarks.md).<br>
Every cell comes from `python benchmarks/bench.py`.

MIT licensed · 1,156 tests passing · Python 3.10–3.14

<div align="center">

[![tests](https://img.shields.io/github/actions/workflow/status/simomistralii/np-lab/ci.yml?branch=main&style=for-the-badge&label=tests&labelColor=0b1030&logo=githubactions&logoColor=5ef2ff)](https://github.com/simomistralii/np-lab/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/np-hard-lab?style=for-the-badge&labelColor=0b1030&color=8b7bff&logo=pypi&logoColor=white)](https://pypi.org/project/np-hard-lab/)
[![Python](https://img.shields.io/pypi/pyversions/np-hard-lab?style=for-the-badge&labelColor=0b1030&color=5ef2ff&logo=python&logoColor=white)](https://pypi.org/project/np-hard-lab/)
[![License: MIT](https://img.shields.io/badge/license-MIT-ff5ec8?style=for-the-badge&labelColor=0b1030)](LICENSE)
[![P vs NP](https://img.shields.io/badge/P%20vs%20NP-still%20open-ff5ec8?style=for-the-badge&labelColor=0b1030)](docs/p-vs-np.md)

The research bench goes further: hard instances with known answers, a claim checker that breaks a candidate algorithm and says where, exact circuit complexity, checked resolution proofs, the three barriers as a checklist, and the statement itself in Lean 4.

[Quick start](#-quick-start) ·
[Research bench](#-the-research-bench) ·
[Why np-lab](#-why-np-lab) ·
[How it fits together](#-how-it-fits-together) ·
[Solvers](#-problems-and-solvers) ·
[Benchmarks](#-benchmarks-against-the-solvers-people-already-use) ·
[Docs](#-documentation-map) ·
[Contributing](#-contributing)

</div>

> [!IMPORTANT]
> **np-lab does not solve P vs NP, and nothing in it claims to.** It is open (Clay Millennium Prize, 1 million USD). What np-lab is for: running the experiments a serious attempt has to survive, computing the quantities a proof would have to bound, and refuting a wrong claim in seconds instead of months. [IMPACT.md](IMPACT.md) records what the project has measured, including what it has not achieved.

## ❓ Why this exists

The objective of this project is to resolve P versus NP: whether every problem whose answer can be checked quickly can also be solved quickly.

No resolution is claimed here, and nothing in this repository is progress toward one. What np-lab contributes is the part of the question that can be attacked with code: measured solvers on the same hard instances, reproducible benchmarks, and an honest comparison that says what backs every answer.

Every number in the table comes from one command, the instances are seeded so the same ones come back on every run, and the evidence column says whether an answer rests on a checked witness, on a solver's own verdict, or on nothing at all. A claim about how hard a problem is can then be tested rather than asserted.

<p align="center">
  <img src="https://raw.githubusercontent.com/simomistralii/np-lab/main/docs/assets/bench-run.png" alt="A terminal running python benchmarks/bench.py --stdout: the generated table of instances, solvers, times, and what backs each answer" width="100%">
</p>

One command, one run: `python benchmarks/bench.py --stdout` on a 1-CPU Linux box on 2026-12-26, 78 rows in 37 seconds, every number from that run, cropped in the middle. What the evidence column means, and the whole table, are in [docs/benchmarks.md](docs/benchmarks.md).

## ⚡ Quick start

```bash
pip install np-hard-lab                 # import name: nplab
pip install "np-hard-lab[adapters]"     # + PySAT and OR-tools CP-SAT, for the published comparison
pip install "np-hard-lab[ml]"           # + numpy, for the learned components in nplab.ml
```

The PyPI name is `np-hard-lab` because `np-lab` is blocked on PyPI as too similar to an existing project. Requires Python 3.10+ (CI runs 3.10 to 3.14).

From the command line, a 10-city tour solved three ways:

```console
$ nplab tsp --n 10 --seed 3
nearest neighbor: 311
2-opt:            306
optimal (Held-Karp): 306
```

From Python. The Python examples below are run by the test suite (`tests/test_readme.py`), which also runs the tour example above, so those outputs stay true:

```python
>>> from nplab import dpll, tsp_held_karp, subset_sum_meet_in_middle
>>> dpll([[1, 2], [-1, 2], [-2, 3]])                  # SAT: clauses as signed literals
{1: False, 2: True, 3: True}
>>> tsp_held_karp([[0, 1, 2], [1, 0, 1], [2, 1, 0]])  # TSP: (cost, tour)
(4, [0, 2, 1, 0])
>>> subset_sum_meet_in_middle([3, 34, 4, 12, 5, 2], 9)
[4, 5]
```

New here? [docs/tutorial.md](docs/tutorial.md) is a twenty-minute walkthrough: one instance, two solvers, the two interchange formats and the benchmark table, with every command and its real output. The [API reference](docs/api.md) lists the public signatures and runnable examples.

## 🔬 The research bench

`nplab.research` is the part aimed at the problem itself rather than at explaining it. Four tools, each answering a different question about a claim.

```console
$ nplab research attack --solver cdcl --family pigeonhole --max-size 7 --seeds 1
candidate: cdcl
verdict: exponential

  pigeonhole     sizes 2-7       exponential
                  work ~ 2^(2.277 n) in steps

Every answer checked out. That is not a proof of anything: the families
are finite, and a fit over a handful of sizes cannot tell n^20 from 2^n.
See docs/barriers.md for what a real proof would have to do.
```

Work is counted in the solver's own decisions and conflicts, not in seconds, so that run repeats exactly on any machine.

**1. Hard instances whose answers are known.** Seven families, deterministic in their seed. Four have answers that follow from the construction, so a wrong answer is caught without trusting any solver: `planted-3sat` (satisfiable by construction), `pigeonhole` (exponential for resolution, Haken 1985), `tseitin` (exponential for resolution, Urquhart 1987, but easy for Gaussian elimination), `ordering` (polynomial proofs, wide ones), `factoring` (satisfiable exactly when N has a non-trivial factorisation). `random-3sat` at the threshold ratio is there because it is hard for everything, and `random-2sat` is the control that any honest algorithm has to look polynomial on.

**2. A claim checker.** Give `attack` a function from a CNF to a model or `None`. Every claimed model is evaluated against the formula, every answer is held against the family's known answer, every UNSAT on an unknown instance is cross-checked against complete CDCL, and the work at each size is fitted against both growth models. The report names the smallest instance that broke the claim and the one-line command to reproduce it.

**3. The quantities a proof would have to bound.** Exact circuit complexity of small functions, computed by asking a SAT solver for size 0, 1, 2, ... in turn, so every "no" is an UNSAT verdict rather than a guess, and cross-checked against an independent search. Resolution refutations that are checked step by step, searched by width, or built from a DPLL tree.

```console
$ nplab research minimize --function majority --n 3
function: majority on 3 inputs (truth table 0xe8)
exact circuit complexity over the full binary basis: 4 gates
  gate 3: nor(node 0, node 2)
  gate 4: op1101(node 1, node 3)
  gate 5: nand(node 0, node 2)
  gate 6: nand(node 4, node 5)
counting says some 3-input function needs at least 2 gates
```

That one line is the whole problem in miniature: counting shows almost every function needs about 2^n / n gates, and the best lower bound known for an explicit function in NP is about 3.1n (Li and Yang, 2022).

**4. The barriers, as a checklist.** `nplab research barriers` asks the questions a proof sketch has to answer about relativization (Baker, Gill and Solovay 1975), natural proofs (Razborov and Rudich 1994) and algebrization (Aaronson and Wigderson 2008), plus the errors that sink most attempts before the barriers do. `review()` takes the answers and says what the sketch is still behind.

**And the statement itself, in Lean 4.** [`formal/`](formal) defines P, NP, NP-hardness and NP-completeness over an explicit machine model, with no dependencies, and proves the provable part: P is contained in NP, the two answers are exclusive, and one polynomial-time algorithm for an NP-complete language collapses the classes. Cook-Levin, `PEqNP` and `PNeNP` are stated and not proved. `lake build` takes seconds and runs in CI.

[docs/research.md](docs/research.md) is the full tour; [docs/barriers.md](docs/barriers.md) explains each barrier; [docs/known-results.md](docs/known-results.md) maps what is actually known, with dates.

## 🧭 Why np-lab

<p align="center">
  <img src="https://raw.githubusercontent.com/simomistralii/np-lab/main/docs/assets/hero.svg" alt="np-lab: a workbench for attacking P vs NP, with tested solvers, hard instances and checked proofs" width="100%">
</p>

|  |  |
|---|---|
| 🧪 **Cross-checked, not just tested** | Exact solvers are checked against each other and against brute force on hundreds of random instances, with Hypothesis property tests, golden tests and a backtest (`benchmarks/verify.py`) that runs in CI. |
| 🔬 **Evidence on every answer** | The benchmark table says what backs each result: a satisfying assignment checked against the formula, a solver's own verdict, or nothing. A heuristic never gets to call itself optimal. |
| 🔁 **Reductions you can run** | Vertex cover ↔ independent set and 3-SAT → independent set, with tests that the answer is preserved. |
| 🔌 **Real formats, real rivals** | Reads and writes DIMACS CNF and TSPLIB, and times its own solvers next to MiniSat, Glucose and OR-tools CP-SAT through one interface. |
| 🧩 **Bring your own solver** | Register a solver in a few lines, or ship an `nplab.solvers` entry point, and it joins the same table on the same instances. |
| 🔬 **A bench, not just a demo** | Hard families with known answers, a claim checker that refutes a candidate and hands back the instance, exact circuit complexity, checked resolution proofs, the barriers as a checklist, and P vs NP stated in Lean. |
| 🤖 **Learned heuristics, honestly scored** | Two small numpy models (SAT solver selection, TSP edge scoring) compared against classical baselines on held-out instances, with the results reported as they came out. |

## 🛰️ How it fits together

```mermaid
flowchart LR
    subgraph IN["Instances"]
        direction TB
        I1["DIMACS CNF"]
        I2["TSPLIB"]
        I3["Seeded generators<br/>random_ksat · random_euclidean · random_graph"]
        I4["Families with known answers<br/>pigeonhole · xor_chain · planted_ksat · Petersen"]
    end
    subgraph SOLVE["Solvers"]
        direction TB
        S1["Exact<br/>brute force · DPLL · CDCL · Held-Karp · DP · Bron-Kerbosch"]
        S2["Heuristics and approximations<br/>WalkSAT · 2-opt · greedy · 2-approx"]
        S3["Learned, nplab.ml<br/>solver selection · edge scoring"]
        S4["Adapters<br/>PySAT · OR-tools CP-SAT"]
        S5["Your plugin<br/>nplab.solvers entry point"]
    end
    subgraph RB["Research bench"]
        direction TB
        R1["Hard families<br/>pigeonhole · tseitin · ordering · factoring · planted"]
        R2["Claim checker<br/>answers verified · growth fitted"]
        R3["Lower-bound experiments<br/>exact circuit size · checked resolution proofs"]
        R4["Barrier checklist<br/>relativization · natural proofs · algebrization"]
    end
    subgraph EV["Evidence"]
        direction TB
        E1["witness verified"]
        E2["solver verdict"]
        E3["none"]
    end
    subgraph OUT["Outputs"]
        direction TB
        O1["docs/benchmarks.md"]
        O2["runtime charts"]
        O3["CLI text and --json"]
    end
    IN --> SOLVE --> EV --> OUT
    IN --> RB
    SOLVE --> RB
    RB --> OUT
```

## 🧮 Problems and solvers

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

> [!NOTE]
> Subset sum and knapsack DP are fast only when the numbers are small. Their running time depends on the *value* of the target or capacity, not the bit length of the input, so they are pseudo-polynomial and do not put the problem in P.

More of the API, every output checked by `tests/test_readme.py`:

```python
>>> from nplab import set_cover_greedy, max_independent_set, hamiltonian_cycle, sat3_to_independent_set
>>> set_cover_greedy(4, [[0, 1], [2, 3], [1, 2]])      # indices of the chosen subsets
[0, 1]
>>> max_independent_set(4, [(0, 1), (1, 2), (2, 3)])
[0, 2]
>>> hamiltonian_cycle(3, [(0, 1), (1, 2), (2, 0)])
[0, 1, 2, 0]
>>> n, edges, k = sat3_to_independent_set([[1, 2, 3], [-1, 2, -3]])
>>> n, k        # satisfiable iff this graph has an independent set of size k
(6, 2)
```

## 🔁 Reductions

```mermaid
flowchart LR
    SAT["3-SAT"] -->|"sat3_to_independent_set"| IS["Independent set"]
    VC["Vertex cover"] <-->|"vertex set complement"| IS
    IS <-->|"complement graph"| CL["Clique"]
```

The reductions live in `nplab.reductions` (`sat3_to_independent_set`, `vertex_cover_complement`, `independent_set_complement`, `cover_iff_independent`), with tests that the answer is preserved on hundreds of random instances. The clique link is how `max_independent_set` works: it runs the clique solver on `complement_edges`. [docs/reductions.md](docs/reductions.md) walks through each construction.

## 📈 The exponential wall

Log-scale runtime against size (each solver stops once a run takes over 2 seconds).

<table>
<tr>
<td><img src="https://raw.githubusercontent.com/simomistralii/np-lab/main/docs/1-sat.png" alt="SAT runtime by number of variables"></td>
<td><img src="https://raw.githubusercontent.com/simomistralii/np-lab/main/docs/2-tsp.png" alt="TSP runtime by number of cities"></td>
<td><img src="https://raw.githubusercontent.com/simomistralii/np-lab/main/docs/3-subset_sum.png" alt="Subset sum runtime by number of items"></td>
</tr>
</table>

What the charts show, with every solver stopped once a run passes two seconds: exact brute force hits that cutoff at roughly 20 variables, 10 cities or 30 numbers. DPLL, Held-Karp and meet-in-the-middle push that wall out, but they are still exponential, so they hit a wall too. The nearest neighbor heuristic scales easily but gives up optimality. Timings depend on your machine; `python benchmarks/run.py` regenerates the charts.

## 🏁 Benchmarks against the solvers people already use

`nplab.adapters` wraps PySAT (SAT) and OR-tools CP-SAT (TSP) behind the same interface np-lab's own solvers use, so the harness times them on equal terms. A few rows from the published table, [docs/benchmarks.md](docs/benchmarks.md), where every cell is reproducible with `python benchmarks/bench.py`:

| Instance | np-lab | Compiled solvers | Evidence |
|---|---|---|---|
| Pigeonhole PHP(8,7), 56 vars, UNSAT | DPLL 0.538 s · CDCL 1.824 s | MiniSat 2.2 0.093 s · Glucose 4 0.200 s | solver verdict |
| Random 3-SAT, 100 vars, SAT | CDCL 0.044 s · DPLL 0.357 s | MiniSat 2.2 0.001 s | witness verified |
| Euclidean TSP, 30 cities | 2-opt 471 · nearest neighbour 534 | CP-SAT 449, optimal status reported in 4.636 s | none for np-lab, solver verdict for CP-SAT |
| Euclidean TSP, 50 cities | 2-opt 552 | CP-SAT 605 at its 5 s limit, no proof | none |

Read plainly: np-lab does not compete with MiniSat or OR-tools on speed, and the table does not pretend otherwise. What it adds is a comparison that says what backs each answer, on instances you can regenerate. The numbers come from one machine, one run per cell.

```python
from nplab.adapters import ORToolsTSPSolver, PySATSolver

PySATSolver("minisat22").solve(clauses)          # SATSolution(satisfiable, model, proven)
ORToolsTSPSolver(time_limit=10).solve(matrix)    # TSPSolution(cost, tour, proven_optimal)
```

Neither library is vendored: install them with `pip install "np-hard-lab[adapters]"`. A missing dependency raises `MissingDependency` naming the install command instead of failing somewhere deep in an import.

## 🧩 Bring your own solver

A solver np-lab has never heard of can be dropped into the same table, on the same instances, with the same timing and the same evidence column. Register one in a few lines, or ship a package with an `nplab.solvers` entry point, and run `python benchmarks/bench.py --plugins`. The harness checks a model against the formula before it writes `witness verified`, keeps a proof claim only from a plugin that declared itself complete, and marks a proven answer that contradicts another one as `conflict`. [docs/plugins.md](docs/plugins.md) has the contract and the worked example of wrapping OR-tools CP-SAT from scratch.

## 🔌 Interoperability: DIMACS CNF and TSPLIB

Instances are not locked inside the package. `read_dimacs_cnf` / `write_dimacs_cnf` read and write DIMACS CNF from a path or an open file; `read_tsplib` / `write_tsplib` and `TSPLIBInstance` read and write TSPLIB (`EUC_2D`, `CEIL_2D`, `GEO`, `ATT`, `EUC_3D`, `MAN_2D`, `MAX_2D`, and `EXPLICIT`). Explicit weights can be read as full matrices or in all eight triangular row and column formats, including `UPPER_DIAG_ROW`. Writing explicit weights uses `FULL_MATRIX` and preserves every distance.

```python
from nplab import TSPLIBInstance, dpll, read_dimacs_cnf, read_tsplib, tsp_held_karp, write_dimacs_cnf, write_tsplib

clauses = read_dimacs_cnf("instance.cnf")            # from another SAT tool
write_dimacs_cnf(clauses, "copy.cnf")                # back out again
dpll(clauses)

instance = read_tsplib("berlin52.tsp")               # from TSPLIB
tsp_held_karp(instance.distance_matrix())            # every TSP solver takes the matrix
write_tsplib(TSPLIBInstance.from_matrix([[0, 1], [1, 0]]), "two-cities.tsp")
```

Unsupported TSPLIB types (`XRAY1`, sparse explicit formats) raise instead of guessing a distance function. [docs/interop.md](docs/interop.md) shows a real round trip for each format.

## 🧬 Structured instance families

`nplab.families` has instances with provable answers, which behave unlike random ones: `pigeonhole(h)` (always UNSAT, hard for resolution-based solvers), `xor_chain(n)`, `planted_ksat(n, m)` (SAT by construction), and path, cycle, complete, complete bipartite, grid and Petersen graphs with known chromatic number, independence number and Hamiltonicity. `random_graph(n, p, seed)` covers the other case: G(n, p) instances with no known answer, deterministic for a given seed, for experiments and for cross-checking solvers against each other. `python benchmarks/families_benchmark.py` cross-checks every solver on them.

`cdcl` is a pure-Python CDCL (watched literals, Luby restarts, LBD-based clause deletion). It is complete and cross-checked against brute force and `dpll`, but it is still exponential in the worst case (pigeonhole needs exponentially long resolution proofs) and far slower than compiled solvers such as MiniSat or CaDiCaL.

## 🤖 AI-assisted solvers (`nplab.ml`)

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

<details>
<summary><b>Results</b> (<code>python benchmarks/ai_benchmark.py</code>, held-out instances, default seeds)</summary>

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

</details>

## 💻 Command line

<details>
<summary><b>Every problem has a subcommand</b> (click to expand)</summary>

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

The `nplab` console script is the same program as `python -m nplab`.

</details>

Every subcommand exits 0 when it found a solution and 1 when there is none (`--k` turns `vertex-cover`, `independent-set` and `clique` into decision questions). A malformed or unreadable input prints one `error: ...` line and exits 2. SAT uses DIMACS-style clauses: `3` is x3, `-3` is NOT x3.

**JSON output.** Pass `--json` before or after any command to get one result object:

```console
$ nplab tsp --n 8 --json | jq -c '{solver, objective}'
{"solver":"held-karp","objective":204}
```

Each result includes `problem`, `status`, `solver`, `answer`, `objective` and `elapsed_s`. Missing answers or objectives are `null`. SAT uses signed literals and distinguishes `UNKNOWN` from `UNSAT`. Heuristic results include an `evidence` field disclaiming optimality. For a random TSP instance without `--solver`, JSON mode returns one tour (Held-Karp up to 15 cities, otherwise 2-opt). Text mode still prints the comparison. Exit codes are unchanged.

## 🧠 P vs NP in one minute

- **P**: problems a computer can *solve* in polynomial time (sorting, shortest path).
- **NP**: problems where a proposed answer can be *checked* in polynomial time (Sudoku, SAT, TSP, subset sum).
- Every P problem is in NP. The open question: is every NP problem also in P? That is, does "easy to check" imply "easy to solve"?
- **NP-hard** problems are at least as hard as everything in NP. Solve one in polynomial time and you solve all of NP. Nobody knows how, and most researchers believe it is impossible (P != NP), but nobody has a proof.
- If P = NP, much of modern cryptography would fail. That is also why searching a Bitcoin key range is a brute force job.

<details>
<summary><b>Common misconceptions</b></summary>

- **"A fast heuristic means P = NP."** No. Worst-case complexity is about all instances; a heuristic that is fast or usually right (WalkSAT, 2-opt, a learned model) is not a polynomial exact algorithm.
- **"The subset-sum DP is polynomial."** It is pseudo-polynomial: O(n * target) is exponential in the *bit length* of the target. Subset sum stays NP-complete.
- **"An approximation solves the problem."** The vertex cover 2-approximation never returns the wrong kind of answer, but it is not exact; a 2x answer is not the optimum.
- **"NP-hard means unsolvable."** It means no known polynomial algorithm. Small and structured instances solve fine, as this repo shows.
- **"AI changes complexity classes."** A learned model that picks a solver or ranks edges is a heuristic. It does not change what is computable or any worst-case bound.
- **"My algorithm passed every test, so P = NP."** Run it through `nplab research attack`. A clean run rules out the usual errors and proves nothing: the families are finite, and no fit over a handful of sizes can tell n^20 from 2^n.
- **"A proof just needs to be clever enough."** It needs to escape relativization, natural proofs and algebrization at once. One known argument does. See [docs/barriers.md](docs/barriers.md).
- **"WalkSAT proving UNSAT."** It cannot. `None` from `walksat` means "found nothing in the flip budget", never "unsatisfiable".

</details>

More depth: [docs/p-vs-np.md](docs/p-vs-np.md), [docs/algorithms.md](docs/algorithms.md), [docs/known-results.md](docs/known-results.md). Attacking it: [docs/research.md](docs/research.md), [docs/barriers.md](docs/barriers.md).

## ✅ Tests, verification and benchmarks

```bash
pip install -e ".[dev]"
pytest -q                      # cross-checked solvers, Hypothesis property tests, golden tests, edge cases, README examples
pytest -q --cov=nplab          # with coverage (CI reports term-missing)
ruff check nplab tests benchmarks examples   # lint (runs in CI)
mypy nplab                     # type check (runs in CI)
python benchmarks/run.py       # regenerates the charts in docs/
python benchmarks/families_benchmark.py   # structured SAT families, cross-checked
python benchmarks/verify.py    # backtest: exact solvers agree, solutions are valid, heuristics stay in bounds
python benchmarks/ai_benchmark.py   # learned components vs classical baselines (add --quick for a fast run)
python benchmarks/bench.py     # regenerates docs/benchmarks.md: instances, solvers, times, proofs (--quick for a few seconds)
python benchmarks/research_benchmark.py   # the research bench: known answers, claim checking, circuit complexity, checked proofs
cd formal && lake build        # the Lean statement of P and NP
```

`benchmarks/verify.py` runs every solver on hundreds of random instances and fails if exact solvers disagree, a returned solution is invalid, a heuristic beats the true optimum, a proven approximation bound (2x for vertex cover, 1/2 for knapsack greedy, ln(n)+1 for set cover greedy) is broken, or the 3-SAT to independent set reduction changes the answer. On 100 instances per problem, nearest neighbor averages about 6% above optimal on small random TSP, and 2-opt about 0.1%. These are small instances, so treat them as sanity checks, not a study.

CI runs lint, types, tests with coverage (the summary is written to the 3.12 job's page and shows on the workflow run), the backtest, the benchmarks and a package build on Python 3.10 to 3.14, plus a job on 3.12 that installs the optional adapters and runs their tests, and a job that builds the Lean development and fails if anything in it is proved by `sorry`.

## 📚 Documentation map

| Read this | When you want to |
|---|---|
| [docs/tutorial.md](docs/tutorial.md) | learn the library end to end in twenty minutes |
| [docs/api.md](docs/api.md) | look up a public function and its signature |
| [docs/algorithms.md](docs/algorithms.md) | understand how each solver works |
| [docs/p-vs-np.md](docs/p-vs-np.md) | get the theory behind the code |
| [docs/research.md](docs/research.md) | attack the problem: hard instances, claim checking, lower-bound experiments |
| [docs/barriers.md](docs/barriers.md) | learn why most proof attempts are refutable without being read |
| [docs/known-results.md](docs/known-results.md) | see what is settled, what is partial, and where each result stops |
| [formal/](formal) | read P and NP written down in Lean 4 |
| [docs/reductions.md](docs/reductions.md) | follow each reduction step by step |
| [docs/interop.md](docs/interop.md) | move instances in and out with DIMACS and TSPLIB |
| [docs/benchmarks.md](docs/benchmarks.md) | see the full comparison table |
| [docs/plugins.md](docs/plugins.md) | add your own solver to the comparison |
| [examples/](examples/) | run scripts and notebooks (`01_sat_tour.py` to `04_interop.py`, `tour.ipynb`, `tutorial.ipynb`); the tests run all of them |
| [IMPACT.md](IMPACT.md) | see what the project has measured, and what it has not achieved |
| [CHANGELOG.md](CHANGELOG.md) | see what changed in each release |

## 🤝 Contributing

Issues and pull requests are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) lists the checks CI runs, how to report a bug and how to propose a change; [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) applies to every space this project uses. Open issues labelled `good first issue` are scoped for a first contribution.

```bash
pip install -e ".[dev]"
pre-commit install            # ruff, mypy and hygiene hooks on each commit
python -m build && twine check dist/*   # packaging check; published on PyPI as `np-hard-lab`
```

## 📎 Cite and license

If you use np-lab in teaching, research or a benchmark, GitHub's **Cite this repository** button reads [CITATION.cff](CITATION.cff). MIT licensed, see [LICENSE](LICENSE).
