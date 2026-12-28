# Impact

np-lab (on PyPI as `np-hard-lab`) is new and small. This page records what it has actually done, with the numbers and where each one comes from. No projections, no invented users.

## What it is

Two things. A research bench aimed at P vs NP itself, and a Python library and
command-line tool for ten classic NP-hard problems.

The bench (`nplab.research`, added in 0.12.0) generates instance families whose
answers follow from their construction, runs a candidate algorithm over them and
checks every answer against the formula and against a complete solver, fits the
measured work against polynomial and exponential growth, computes the *exact*
circuit complexity of small functions by repeated UNSAT verdicts, checks
resolution refutations step by step, and holds a proof sketch up against
relativization, natural proofs and algebrization. `formal/` states P, NP and
NP-completeness in Lean 4 and proves the three things that are provable. It does
not solve P vs NP and says so in its own output.

The library part is a Python library and command-line tool for ten classic NP-hard problems: SAT, TSP, subset sum, knapsack, vertex cover, max clique, independent set, graph coloring, Hamiltonian cycle and set cover. Each problem ships several algorithms, exact where an exact one is known and heuristic where none is, plus reductions between problems and scripts that time the algorithms against each other. Every one of the ten is reachable from the command line (`python -m nplab`). It does not claim to solve P vs NP; the README says so near the top.

Instances move in and out through the formats the field uses: DIMACS CNF for SAT and TSPLIB for TSP, both read and written without loss. The TSPLIB reader covers seven of the coordinate distance types (`EUC_2D`, `CEIL_2D`, `GEO`, `ATT`, `EUC_3D`, `MAN_2D`, `MAX_2D`) and all nine explicit matrix formats (`FULL_MATRIX` and the eight triangular ones); a type it does not know raises rather than guessing a distance. Optional adapters put PySAT and OR-tools CP-SAT behind the same interface as np-lab's own solvers, so a comparison can time all of them on equal terms.

## Who it is for

People learning and teaching algorithmic problem solving: students meeting NP-hardness for the first time, teachers who want runnable examples for a class, and self-learners who want to watch brute force hit a wall and then see a smarter algorithm push the wall back. The PyPI classifiers name `Intended Audience :: Education` and `Topic :: Education`.

A second audience is anyone who wants a comparison they can rerun: the benchmark table says what backs each answer (a checked satisfying assignment, a solver's own verdict, or nothing), and one command regenerates it on their own machine.

## Measured state, 28 December 2026

A snapshot taken on 28 December 2026. [docs/benchmarks.md](docs/benchmarks.md) is the live table this page draws from, regenerated whenever the benchmark harness runs, so where the two differ, that file is the current one.

| Fact | Value | Where it comes from |
| --- | --- | --- |
| PyPI release | `np-hard-lab` 0.13.1, published 28 December 2026 | https://pypi.org/pypi/np-hard-lab/json |
| Downloads, last month | 1,598 | https://pypistats.org/api/packages/np-hard-lab/recent |
| Downloads, last week | 564 | https://pypistats.org/api/packages/np-hard-lab/recent |
| Licence | MIT | `LICENSE`, PyPI metadata |
| Test suite | 1,156 tests passing, 2 skipped without the optional PySAT and OR-tools extras | `pytest -q` on Python 3.10.12, 28 December 2026 |
| CI | every push and pull request, on Python 3.10, 3.11, 3.12, 3.13 and 3.14: lint, type check, tests, backtest, benchmarks (the research bench included), package build; plus an adapter job on 3.12 and a job that builds the Lean development and fails on any `sorry` | `.github/workflows/ci.yml` |
| Commits | 241 at the time of writing | GitHub API, `commits?per_page=1` |
| Published comparison | 78 rows across SAT, TSP and vertex cover, reproducible with `python benchmarks/bench.py` | `docs/benchmarks.md` |
| Stars, forks, downstream dependents | 0, 10, none found | GitHub API; GitHub code search for `np-hard-lab` |

That last row is the honest part. The project is twenty-five days old: nobody depends on it and it has no stars. Thirteen outside pull requests from nine people have been merged (#6, #10, #17, #18, #19, #20, #21, #24, #25, #28, #30, #32, #41), plus one dependency bump from Dependabot (#34), covering the TSPLIB reader, the CLI's JSON output, the API reference, the contributor forms and vertex cover in the published table, but none of them touches the core solvers or the research bench, so there is no outside review of the algorithms or of the bench's claims. PyPI download counts include mirrors, CI jobs and automated installs: the month is 1,598 and the week 564, up from 338 and 269 on 19 December, a jump far too fast to be people and almost certainly automated installs and the project's own CI, so neither number should be read as users.

## What the research bench has established

Measured on the machine that ran the test suite, all of it reproducible with
`python benchmarks/research_benchmark.py`:

- Exact circuit complexity over the full binary basis, computed two independent
  ways that agree on every function: all 16 functions of two inputs, and all 256
  of three inputs. Parity on three inputs needs 2 gates, majority 4, parity on
  four inputs 3. Each "no" below those numbers is an UNSAT verdict from a
  complete solver, not a failed search.
- The counting bound in the same units: some 10-input function needs at least 75
  gates, and the rate grows like 2^n / n. The best lower bound known for an
  explicit function in NP is about 3.1n (Li and Yang, 2022). The bench puts both
  numbers on screen because the distance between them is the problem.
- np-lab's CDCL on the pigeonhole principle, with work counted in decisions plus
  conflicts so the figure repeats exactly: the fit is exponential, about
  2^(2.28 n), against a polynomial fit of n^6.2 with eight times the residual.
  That is Haken's 1985 theorem showing up in a measurement.
- Tree-like resolution refutations of PHP(n+1, n), every step checked: 5, 19,
  64, 269 and 1445 steps for 1 to 5 holes.
- Smallest refutation width for PHP(n+1, n) is n for 1, 2 and 3 holes. Past that
  the width-bounded closure outgrows the search budget, and the search says so
  rather than hanging.
- Every family that claims to know its answer agrees with the complete solver at
  the sizes CI checks, and `factoring` instances recover a real factorisation
  from the model rather than taking the solver's word for it.

None of this is progress on the problem, and the bench's own output says so at
the end of every clean run. What it is: the experiments a claim has to survive,
made cheap enough to run before making the claim.

## What the benchmarks show

Everything below comes from scripts in `benchmarks/` and can be reproduced on your own machine. None of it is a claim about worst-case complexity. The published table is [docs/benchmarks.md](docs/benchmarks.md); its own header records the machine and Python version it was generated on (Windows 11, 12 CPUs, Python 3.12.14) and says every cell is a single run.

- `benchmarks/verify.py` runs every solver on 100 random instances per problem and exits non-zero if two exact solvers disagree, a returned solution is invalid, a heuristic beats the true optimum, or a proven approximation bound is broken. It runs in CI on every push.
- Brute force stops being usable at roughly 20 variables (SAT), 10 cities (TSP) and 30 numbers (subset sum) on the machine that generated the charts in `docs/`. DPLL, Held-Karp and meet-in-the-middle push that wall out by orders of magnitude and then hit their own wall, which is the point: they are still exponential.
- On small random TSP instances, nearest neighbour averages about 6% above the optimum and 2-opt about 0.1%.
- The learned SAT solver selector picks the cheaper strategy on 89% of held-out formulas, but beats always-DPLL by only about 1% in total steps. The learned TSP edge scorer roughly ties greedy-edge at the sizes it was trained near and is worse at n=40. Both results are reported as they came out.

Against the solvers people already use, on the same instances and the same machine:

- Pigeonhole PHP(8,7), 56 variables, unsatisfiable: np-lab DPLL 0.538 s, np-lab CDCL 1.824 s, MiniSat 2.2 0.093 s, Glucose 4 0.200 s. The compiled solvers are 2.7 to 20 times faster here, which is what you would expect from C with better data structures.
- Random 3-SAT at 4.3 clauses per variable, 100 variables: np-lab CDCL 0.044 s and DPLL 0.357 s, against 1 to 2 milliseconds for MiniSat and Glucose. Every SAT answer there is an assignment checked against the formula, on both sides.
- Euclidean TSP, 30 cities: OR-tools CP-SAT reports an optimal tour of 449 in 4.636 s. np-lab's 2-opt reaches 471 (4.9% above it) and nearest neighbour 534 (18.9%), neither with a claim of optimality behind it.
- Euclidean TSP, 50 cities: CP-SAT hits its 5 s limit at 605 and the table records no claim for it; 2-opt reaches 552. WalkSAT reports `unknown` rather than UNSAT on the unsatisfiable instances, because an incomplete search proves nothing.

Read plainly: np-lab does not compete with MiniSat or OR-tools on speed, and the table does not pretend otherwise. What it adds is a comparison that says what backs each answer, runs on instances you can regenerate, and takes every solver, including its own, through the same interface.

## What is missing

Not a roadmap, just the gaps a reader would find anyway: no dependent projects, no external review of the solvers themselves, and a comparison that covers three problem families on small seeded instances, not the SAT competition benchmark suites or large TSPLIB instances. The numbers come from one machine and one run per cell. The adapters are optional, so their tests run in CI on one Python version (3.12), since OR-tools publishes no 3.13 wheel yet. A first project that uses the package is the milestone that would move this page; the first outside contribution landed on 15 December 2026 and there are thirteen now.
