# Changelog

## 0.5.0 (2026-12-03)

- `nplab.cdcl`: a small complete CDCL SAT solver (first-UIP clause learning,
  backjumping, activity heuristic, phase saving), cross-checked against
  brute force and DPLL. Teaching-sized: no restarts or clause deletion, and
  slower than `dpll` on pigeonhole formulas in pure Python.
- `nplab.families`: structured instances with known answers (pigeonhole,
  XOR chains, planted k-SAT, path/cycle/complete/bipartite/grid/Petersen
  graphs) and `benchmarks/families_benchmark.py`.
- `examples/`: three scripts and a notebook, run by the test suite.
- Packaging: PyPI metadata, `py.typed`, `requires-python >= 3.10` (matches
  the tested CI matrix), CI builds the package and runs `twine check`.
  Nothing is published to PyPI.
- `.pre-commit-config.yaml` (ruff, mypy, hygiene hooks); CI coverage summary
  in the job summary.
- README feature tables and usage examples now cover set cover, independent
  set, Hamiltonian cycle and reductions.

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
