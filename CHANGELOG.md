# Changelog

## 0.4.0 (2026-12-03)

- Full type annotations across the package (mypy clean) and ruff linting in CI.
- Input validation with clear `ValueError`s, and systematic edge-case tests
  (empty graphs, n=0/1, empty clause lists, asymmetric TSP matrices).
- `dpll` upgraded: pure-literal elimination + Jeroslow-Wang branching; the
  original version kept as `dpll_basic`.
- New problems: set cover (exact + greedy ln(n) approximation), independent
  set (via complement clique), Hamiltonian cycle (backtracking).
- New `nplab.reductions`: vertex cover <-> independent set and
  3-SAT -> independent set, with correctness tests.
- Hypothesis property-based tests, golden tests, coverage reporting in CI
  (99%), CI matrix Python 3.10-3.13.
- `benchmarks/verify.py` extended to the new solvers and the reduction.
- Docs: `docs/p-vs-np.md`, `docs/reductions.md`, `docs/algorithms.md`;
  README gains a "Common misconceptions" section.
- Still not a P vs NP proof; that line stays.

## 0.3.0 (2026-12-03)

- `nplab.ml`: learned SAT solver selector and learned TSP edge scorer
  (pure numpy), with held-out benchmarks and strict correctness checks.

## 0.2.0 (2026-12-03)

- WalkSAT, #SAT counting, DIMACS I/O; TSP 2-opt, MST bound; knapsack;
  vertex cover, clique, coloring; CLI; 373 tests.

## 0.1.0 (2026-12-03)

- Initial release: SAT, TSP and subset-sum solvers, benchmarks, charts.
