# np-lab

[![tests](https://github.com/simomistralii/np-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/simomistralii/np-lab/actions)

A small, tested Python lab for **NP-hard problems** (SAT, TSP, subset sum, knapsack, vertex cover, clique, coloring): several solvers per problem, benchmarks, and charts that show where brute force breaks and what smarter algorithms buy you.

> **np-lab does not solve P vs NP.** It is an open problem (Clay Millennium Prize, 1 million USD). This repo shows *why* it is hard, with code you can run.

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
| | `dpll` (unit propagation + backtracking) | worst case exponential, far faster in practice | yes |
| TSP | `tsp_brute_force` | O(n!) | yes |
| | `tsp_held_karp` (dynamic programming) | O(n^2 2^n) | yes |
| | `tsp_nearest_neighbor` | O(n^2) | no, heuristic |
| | `walksat` (local search) | incomplete, can miss solutions | no, can fail on SAT; never wrong when it answers |
| | `count_models` (#SAT) | exponential | yes |
| TSP (cont.) | `tsp_two_opt` (local search) | O(n^2) per pass | no, heuristic |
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

Note on subset sum DP: it is fast only when the numbers are small. Its running time depends on the *value* of the target, not the bit length of the input, so it does not put the problem in P.

## Usage

```python
from nplab import dpll, tsp_held_karp, subset_sum_meet_in_middle

dpll([[1, 2], [-1, 2], [-2, 3]])          # {1: True, 2: True, 3: True}
tsp_held_karp([[0, 1, 2], [1, 0, 1], [2, 1, 0]])   # (4, [0, 2, 1, 0])
subset_sum_meet_in_middle([3, 34, 4, 12, 5, 2], 9)  # [4, 5]
```

Command line:

```bash
python -m nplab sat problem.cnf              # DPLL on a DIMACS file (add --local-search for WalkSAT)
python -m nplab tsp --n 12 --seed 3          # nearest neighbor vs 2-opt vs optimal
python -m nplab subset-sum 3 34 4 12 5 2 --target 9
```

SAT uses DIMACS-style clauses: `3` is x3, `-3` is NOT x3.

## Tests and benchmarks

```bash
pip install -e . pytest matplotlib
pytest -q                      # solvers cross-checked against each other on random instances
python benchmarks/run.py       # regenerates the charts in docs/
python benchmarks/verify.py    # backtest: exact solvers agree, solutions are valid, heuristics stay in bounds
```

`benchmarks/verify.py` runs every solver on hundreds of random instances and fails if exact solvers disagree, a returned solution is invalid, a heuristic beats the true optimum, or a proven approximation bound (2x for vertex cover, 1/2 for knapsack greedy) is broken. It also runs in CI. On 100 instances per problem, nearest neighbor averages about 6% above optimal on small random TSP, and 2-opt about 0.1%. These are small instances, so treat them as sanity checks, not a study.

## Results

Log-scale runtime vs size (each solver stops once a run takes over 2 seconds).

![SAT](docs/1-sat.png)
![TSP](docs/2-tsp.png)
![Subset sum](docs/3-subset_sum.png)

What the charts show: exact brute force hits a wall at roughly 20 variables, 10 cities or 30 numbers. DPLL, Held-Karp and meet-in-the-middle push that wall out, but they are still exponential, so they hit a wall too. The nearest neighbor heuristic scales easily but gives up optimality. Timings depend on your machine.

## License

MIT
