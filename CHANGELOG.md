# Changelog

## 0.13.1 (2026-12-28)

Documentation release. No code changes: the package is what 0.13.0 shipped.

- The README's first screen now opens with what np-lab is and who it is for,
  the install command, and one measured result from the published table,
  instead of a full-width banner. The hero illustration moves to "Why np-lab",
  and the badges are trimmed to the tests, PyPI version, Python versions,
  licence and the P vs NP still-open badge, which now fit on one row.
- The hand-written benchmark rows in the README now match the generated table
  in `docs/benchmarks.md`, which disagreed on every timing and on the 50-city
  CP-SAT cost.

## 0.13.0 (2026-12-26)

- The published benchmark table gains its first graph family: vertex cover,
  contributed by [@Shivadarshan-HM](https://github.com/Shivadarshan-HM) in
  [#41](https://github.com/simomistralii/np-lab/pull/41), from
  [#16](https://github.com/simomistralii/np-lab/issues/16). `nplab.benchmark`
  gains a `VertexCoverSolver` protocol, `BuiltinVertexCoverSolver`,
  `VertexCoverSolution` and `run_vertex_cover`, which checks every returned
  cover against the graph, rejects duplicates, out-of-range vertices and
  non-integers, and refuses two proven solvers that disagree on the size.
  `benchmarks/bench.py` runs path, cycle, complete, complete bipartite, grid,
  Petersen and seeded random instances, with the exact solver capped at n=22
  and the 2-approximation alongside it. The table is 78 rows, up from 54; exact
  rows read `solver verdict` and approximation rows read `none`, because the
  harness checks that a cover covers every edge and not that it is minimal.
- The README opens with why the project exists: the objective, and what this
  repository contributes to it, followed by a still of the benchmark run
  generated from a real run of `python benchmarks/bench.py`. No claim in it
  outruns what the code proves.

## 0.12.1 (2026-12-20)

- Release plumbing only: the library is the same code as 0.12.0, and nothing
  in `nplab` behaves differently.
  - The release workflow now uploads with the repository secret
    `PYPI_API_TOKEN` instead of the PyPI trusted-publishing exchange, and it
    uploads with `twine upload --skip-existing`, so a version that is already
    on the index does not fail the run.
  - Why the 0.12.0 release page is red: it was published before that change,
    the trusted-publishing exchange had no publisher configured on PyPI, and
    the upload step failed with `invalid-publisher`. The package itself
    reached the index that day, by hand. That page stays as it is rather than
    being re-cut.

## 0.12.0 (2026-12-20)


- `nplab.research`: a bench for attacking P vs NP rather than illustrating it.
  - `hard`: seven instance families, deterministic in their seed, four of them
    with answers that follow from the construction (`planted-3sat`,
    `pigeonhole`, `tseitin`, `ordering`, `factoring`), one hard case with no
    known answer (`random-3sat` at the threshold ratio) and one control that an
    honest algorithm has to look polynomial on (`random-2sat`).
  - `attack`: hand it a candidate SAT algorithm and it checks every claimed
    model against the formula, every answer against the known answers, every
    UNSAT on an unknown instance against complete CDCL, and fits the work at
    each size. It reports the smallest instance that broke the claim and the
    command to reproduce it. `cdcl_candidate` reports deterministic work
    (decisions plus conflicts), so a run repeats exactly on any machine.
  - `scaling`: fits `a * n^b` against `a * 2^(b*n)` by least squares on the
    logarithms, shows both residuals, and says "inconclusive" when the two are
    close rather than picking a winner.
  - `circuits`: Boolean circuits over the full binary basis, the Tseitin
    transform to CNF (the executable core of Cook-Levin), and *exact* circuit
    complexity of small functions by asking a SAT solver for size 0, 1, 2, ...
    in turn, cross-checked against an independent breadth-first search. The
    counting bound is computed too, which puts the 2^n/n versus 3.1n gap on
    screen.
  - `proof_complexity`: a resolution proof checker that names the first wrong
    step, a width-bounded saturation search with explicit budgets, and tree-like
    refutations built from a DPLL search tree. Pigeonhole and Tseitin formulas
    show their exponential growth.
  - `barriers`: relativization, natural proofs and algebrization as a checklist
    a proof sketch has to answer, with the errors that sink most attempts, and
    `review()` to report what a sketch is still behind.
- `nplab research` on the command line: `families`, `reproduce`, `attack`,
  `minimize`, `refute` and `barriers`, each with `--json`.
- Two more reductions in `nplab.reductions`: `sat_to_3sat` (any CNF to exactly
  three literals per clause, with fresh variables) and `sat3_to_subset_sum`
  (the base-10 construction from Sipser), both with the answer checked.
- `formal/`: P, NP, NP-hardness and NP-completeness in Lean 4 over an explicit
  machine model, with no dependencies. Three things proved (P is contained in
  NP, the two answers are exclusive, one polynomial algorithm for an
  NP-complete language collapses the classes) and three stated and not proved
  (Cook-Levin, `PEqNP`, `PNeNP`). CI builds it and fails if anything is proved
  by `sorry`.
- New docs: [docs/research.md](docs/research.md) tours the bench,
  [docs/barriers.md](docs/barriers.md) explains why most attempts are refutable
  without being read, and [docs/known-results.md](docs/known-results.md) maps
  what is settled, what is partial and where each result stops, with dates.
- README: the front page now leads with the bench. Its two research examples are
  deterministic and run by `tests/test_readme.py`, so their output stays true.
- A release workflow: publishing a GitHub release tagged `vX.Y.Z` builds the
  sdist and wheel, runs `twine check` and uploads to PyPI through trusted
  publishing, so the repository holds no API token.
  `.github/check_release_version.py` refuses a tag that disagrees with
  `pyproject.toml`, `nplab.__version__` or the first CHANGELOG heading, because
  PyPI never lets a version be replaced. Running the workflow by hand builds and
  checks without publishing. `CONTRIBUTING.md` has the steps and the one-time
  PyPI setup.
- CI runs `benchmarks/research_benchmark.py --quick` on every push, which checks
  the known answers, runs the claim checker, cross-checks every exact circuit
  complexity two ways and checks every refutation it builds.
- The README's headline no longer says np-lab is only a demonstration, and the
  note at the top still says plainly that np-lab does not solve P vs NP.

## 0.11.1 (2026-12-20)

- README: a new front page with an animated banner (its tour is the optimum
  for its 12 cities, checked with `tsp_held_karp`), badges, a quick start with
  real output, an architecture diagram, a reductions diagram, a short
  comparison table drawn from `docs/benchmarks.md` and a documentation map.
  Long sections fold away so the page reads top to bottom.
- README examples are now tested: `tests/test_readme.py` runs every `>>>`
  block and the quick start's tour command, which caught and fixed a wrong
  `dpll` output in the old usage example (`{1: False, 2: True, 3: True}`, not
  all `True`).
- CI: read-only token, cancelled superseded runs, pip caching, job timeouts,
  a manual trigger and `fail-fast: false` so one Python version failing no
  longer hides the others. Dependabot keeps actions and dev tools current.
- The version guard can no longer be fooled by prose: `test_version_consistent`
  parses the first CHANGELOG heading, fails when it is `Unreleased`, and
  requires it to agree with `pyproject.toml` and `nplab.__version__`.
- `CITATION.cff` names the current release, and `IMPACT.md` no longer says
  `UPPER_DIAG_ROW` is missing (it is read and tested).
- Four README sentences tightened where they were loose rather than wrong: the
  solver count per problem, which examples the tests run, where the coverage
  summary appears, and the brute-force wall stated as the charts' two-second
  cutoff.

## 0.11.0 (2026-12-20)

- Plugins: `nplab.plugins` lets a solver np-lab does not own run in the same
  benchmark, on the same instances, with the same timing and the same evidence
  column. Register one with `PluginSolver` and `register()`, or ship a package
  with an `nplab.solvers` entry point and it is found by `python
  benchmarks/bench.py --plugins`. `docs/plugins.md` documents the contract and
  wraps OR-tools CP-SAT from scratch as the worked example.
- The evidence column is now enforced for foreign solvers rather than assumed: a
  model has to check out against the formula before the row says `witness
  verified`, a proof claim only survives if the plugin declared itself complete,
  a tour whose cost does not match its own tour is an error, a proven claim that
  contradicts another proven answer is marked `conflict` instead of stopping the
  run, and a plugin that raises costs one error row rather than the whole table.

## 0.10.1 (2026-12-19)

- TSPLIB: `EUC_3D`, `MAN_2D` and `MAX_2D` coordinates are read and written,
  with the section 2 distance functions from the TSPLIB 95 spec. `EUC_3D`
  keeps its third coordinate through a write and read. Contributed by @musaaak
  in #28.
- TSPLIB: `EXPLICIT` weights in `LOWER_ROW`, `UPPER_COL`, `LOWER_COL`,
  `UPPER_DIAG_COL` and `LOWER_DIAG_COL` are expanded to a full symmetric
  matrix, so a file in any of them opens instead of raising. `dumps_tsplib`
  now always writes `FULL_MATRIX`, which also fixes a corrupt file written
  back from a triangular instance. Contributed by @Ash1-gif in #30.
- Documentation: the README's supported TSPLIB types and its Python version
  range are correct again (`GEO` is supported, the matrix is 3.10 to 3.14).
  Contributed by @ravikrishnan707 in #24.

## 0.10.0 (2026-12-19)

- TSPLIB: `EDGE_WEIGHT_TYPE: GEO` instances are read and written, using
  TSPLIB's degrees-and-minutes coordinate conversion and its spherical distance
  formula in integer kilometres. Checked against the published optima for
  `ulysses16` (6859) and `gr17` (2085), not only synthetic instances.
  Contributed by @A3GlS in #21.
- TSPLIB: `EDGE_WEIGHT_TYPE: ATT`, the pseudo-Euclidean distance TSPLIB uses for
  `att48` and `att532`: `rij = sqrt((dx^2 + dy^2) / 10)`, rounded with the same
  `nint` rule as `EUC_2D` and incremented when the rounded value falls below the
  raw one. `docs/interop.md` and `docs/tutorial.md` list the supported types
  again. Contributed by @shishir-katakam in #25.
- CI: the test matrix and the classifiers cover Python 3.14. Contributed by
  @A3GlS in #20.

## 0.9.0 (2026-12-18)

- Command line: `python -m nplab tsp --file PATH` solves a TSPLIB instance, and
  `--solver {held-karp,nearest-neighbor,two-opt,brute-force}` picks the algorithm.
  An explicitly chosen exact solver refuses an instance above its size limit
  instead of running for hours. Contributed by @A3GlS in #17.
- Command line: `--json`, before or after the command, prints one result object
  with `problem`, `status`, `solver`, `answer`, `objective` and `elapsed_s`;
  heuristic answers carry an explicit `evidence` field. Text output is unchanged
  and the exit codes are the same in both modes. Contributed by @jwalith4418-Mj
  in #19.
- `docs/api.md`: a reference for all 58 public names with runnable examples, plus
  a test that fails when `nplab.__all__` gains a name the page does not document.
  Contributed by @limeefun in #18.
- `CITATION.cff`, `SECURITY.md`, and the first GitHub release (v0.8.0).

## 0.8.0 (2026-12-15)

- Interoperability. `nplab.read_dimacs_cnf` / `write_dimacs_cnf` (and the text
  pair `loads_dimacs_cnf` / `dumps_dimacs_cnf`) read and write DIMACS CNF from a
  path or an open file, so a formula can be handed to another SAT tool and read
  back unchanged. Parse errors name the file as well as the line.
- `nplab.read_tsplib` / `write_tsplib` and `nplab.TSPLIBInstance` read and write
  TSPLIB: `EUC_2D` and `CEIL_2D` coordinates with TSPLIB's own rounding, and
  `EXPLICIT` weights as `FULL_MATRIX`, `LOWER_DIAG_ROW` or `UPPER_ROW`. A
  symmetric matrix is written as `TYPE: TSP`, an asymmetric one as `TYPE: ATSP`.
  `TSPLIBInstance.distance_matrix()` feeds every TSP solver in the package.
  Unsupported TSPLIB types raise instead of guessing a distance function.
- `nplab.adapters`: optional PySAT (`PySATSolver`) and OR-tools CP-SAT
  (`ORToolsTSPSolver`) adapters behind the same interface np-lab's own solvers
  use. Neither library is vendored or copied; a missing dependency raises
  `MissingDependency` with the install command, and `pip install
  np-hard-lab[adapters]` installs both. The OR-tools adapter refuses fractional
  distance matrices rather than rounding them, because rounding would change
  the instance and any optimality claim with it.
- `nplab.benchmark`: the harness behind the published table. It wraps every
  solver, np-lab's own and the adapters, in one interface, times each on the
  same instance, and records whether the answer was proven; two proven solvers
  that disagree raise instead of producing a row.
- `benchmarks/bench.py` regenerates `docs/benchmarks.md` in one command, with
  the machine and Python version recorded and `--quick` for a few-second run in
  CI. The first published table compares np-lab's solvers with MiniSat 2.2,
  Glucose 4 and OR-tools CP-SAT on SAT and TSP instances.
- `docs/interop.md`: a real round trip for each format, and what is not
  supported. `examples/04_interop.py` runs both round trips and is run by the
  test suite.
- CI: a separate job installs the adapters on Python 3.12 and runs their tests,
  and the main job runs `benchmarks/bench.py --quick` so the harness cannot
  break silently.

## 0.7.0 (2026-12-15)

- Command line: `python -m nplab` now reaches every problem family. New
  subcommands `knapsack --capacity C 5:10 4:40`, `vertex-cover`,
  `independent-set`, `clique`, `coloring` and `hamiltonian` (`--n N`,
  `--edges "0-1,1-2"`), `set-cover --universe U --subset "0,1"`,
  `reductions sat3-is FILE` and `--version`. The three existing subcommands
  and their exit codes are unchanged: 0 when a solution was found, 1 when
  there is none. `--k` asks the decision question on the three optimization
  subcommands.
- `parse_dimacs` validates the `p cnf` header against the declared clause and
  variable counts, rejects a clause with no terminating `0`, and names the
  offending line in its `ValueError`. Files with no header parse as before.
  Contributed by @jwalith4418-Mj in #6.
- Every subcommand prints one `error: ...` line and exits 2 on a malformed or
  unreadable input instead of dying with a traceback.
- `nplab.is_valid_knapsack`: a knapsack answer is valid when its indices are
  distinct, in range, and fit the capacity, matching `is_valid_subset`,
  `is_valid_tour` and the graph validators. `benchmarks/verify.py` now checks
  the item sets, not only the values.
- `nplab.random_graph(n, p, seed)`: G(n, p) instances, deterministic for a
  given seed. `benchmarks/verify.py` uses it instead of two copy-pasted inline
  generators.
- Fixed a property test that asserted the brute-force and DP knapsack solvers
  return the same item set. They can return different optimal sets, so the
  test now checks that both are feasible.

## 0.6.0 (2026-12-03)

- `nplab.cdcl` rewritten: two-watched-literal propagation, Luby restarts,
  learned-clause deletion ranked by LBD, VSIDS-style activity with decay,
  and local clause minimization. Still complete (None only when UNSAT) and
  cross-checked against brute force and DPLL, including runs with restarts and
  deletion forced on. Pigeonhole with 6 holes: about 0.06 s (was about 0.4 s).
  Still pure Python and exponential in the worst case.
- First PyPI release. Distribution name is `np-hard-lab` (PyPI rejects `np-lab` as too
  similar to the existing `nplab`); the import name stays `nplab`.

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
