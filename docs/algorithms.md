# Notes on the solver families

Short orientation for each problem in np-lab: what the algorithms are, and
what to read into (and out of) their running times.

## SAT (`nplab.sat`)

- `brute_force_sat`: tries all 2^n assignments. The baseline.
- `dpll_basic`: the 1962 Davis-Putnam-Logemann-Loveland backtracking search
  with unit propagation only and first-literal branching.
- `dpll`: the same skeleton plus pure-literal elimination and Jeroslow-Wang
  branching (score literals by 2^-clause-length, branch on the best variable).
  DPLL with good branching already beats brute force by orders of magnitude
  on structured formulas.
- `cdcl`: conflict-driven clause learning. On a conflict it derives the
  first-UIP clause by resolving along the implication graph, adds it to the
  formula (it is implied by the formula, so answers stay correct), and jumps
  back to the second-highest decision level in that clause. Branching uses an
  activity score (VSIDS style, with decay) and phase saving. Propagation uses
  two watched literals per clause, the search restarts on a Luby schedule, and
  learned clauses with a high literal block distance (LBD) are periodically
  deleted so the database stays bounded. It is complete, but it is still pure
  Python and still exponential in the worst case: pigeonhole formulas need
  exponentially long resolution proofs whatever the heuristics.
- `walksat`: local search. INCOMPLETE: when it returns None it only means
  "found nothing within the flip budget", never that the formula is
  unsatisfiable. When it returns an assignment, that assignment is real.
- `count_models`: #SAT, counting satisfying assignments. #P-complete, believed
  strictly harder than SAT itself.

## TSP (`nplab.tsp`)

- `tsp_brute_force`: O(n!). Dead by about n = 11.
- `tsp_held_karp`: O(n^2 2^n) dynamic programming over subsets. Exact, and the
  standard example that clever DP still leaves you exponential.
- `tsp_nearest_neighbor`, `tsp_two_opt`: polynomial heuristics. No constant
  approximation guarantee exists for general TSP (unless P = NP); for metric
  TSP, Christofides guarantees 1.5x and is not implemented here yet.
- `mst_lower_bound`: a minimum spanning tree is a lower bound on the optimal
  tour for symmetric non-negative instances; useful for judging heuristics.

## Subset sum (`nplab.subset_sum`)

- Brute force O(2^n), meet-in-the-middle O(2^(n/2)), and a pseudo-polynomial
  DP in O(n * target). The DP's running time depends on the *magnitude* of the
  numbers, not the input length, so it does not put subset sum in P.

## Knapsack (`nplab.knapsack`)

Same pattern: O(2^n) brute force, pseudo-polynomial O(n * capacity) DP, and a
greedy 1/2-approximation (best of ratio-order packing and the single best
item). The greedy bound is proven, and the tests enforce it.

## Graph problems (`nplab.graph`)

- Vertex cover: O(2^n) exact, and the standard 2-approximation via maximal
  matching (take both endpoints of each matched edge; matched edges are
  disjoint, so any cover pays at least one vertex per edge).
- Max clique: Bron-Kerbosch with pivoting, cross-checked against brute force.
- Independent set: solved as a clique problem on the complement graph, which
  is itself a reduction (see docs/reductions.md).
- Coloring: backtracking k-coloring and the chromatic number by increasing k.
- Hamiltonian cycle: backtracking, exact, small graphs only.

## Set cover (`nplab.set_cover`)

Brute force over subsets, plus the greedy algorithm: repeatedly take the set
covering the most uncovered elements. Greedy is within ln(n) + 1 of optimal,
and that bound is essentially tight for polynomial algorithms (unless P = NP,
roughly: Feige's hardness result).

## Learned components (`nplab.ml`)

Small numpy MLPs that pick a SAT solver per instance or score TSP edges. They
are heuristics trained on tiny instances: correctness never depends on them
(SAT answers are verified, UNSAT comes only from complete search), and they
say nothing about complexity classes. See the README's v0.3 section.
