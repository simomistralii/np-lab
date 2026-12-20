"""A small benchmark harness for np-lab's solvers and the third-party adapters.

The point is comparison on equal terms: every solver, whether np-lab's own or
one from :mod:`nplab.adapters`, is wrapped in the same interface and timed on
the same instances, and the result is one table.

A SAT solver implements ``name``, ``max_size`` and ``solve(clauses) ->
SATSolution``; a TSP solver implements ``name``, ``max_size`` and
``solve(matrix) -> TSPSolution``. ``max_size`` is the largest instance size the
solver is meant for (``None`` for no limit), so brute force can sit in the same
table without being run past the size where it stops being usable.

``evidence`` is the honest column: an answer can rest on a checked witness, on a
solver's own verdict, or on nothing at all. Every model is checked against the
formula, so a satisfiable answer is a witness whoever found it; an unsatisfiable
answer is only the verdict of a complete solver, and np-lab exports no refutation
and verifies none.
"""
from __future__ import annotations

import os
import platform
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import partial
from typing import Protocol

from .sat import Clauses, check_sat
from .tsp import Matrix, is_valid_tour, tour_cost

__all__ = [
    "BuiltinSATSolver",
    "BuiltinTSPSolver",
    "PluginFailure",
    "Row",
    "SATSolution",
    "SATSolver",
    "TSPSolution",
    "TSPSolver",
    "benchmark_header",
    "format_markdown",
    "machine_info",
    "run_sat",
    "run_tsp",
    "timed",
]


class PluginFailure(RuntimeError):
    """A plugin from outside np-lab returned something the harness cannot use.

    Raised when a plugin raises, returns the wrong type, hands back a model that
    does not satisfy the formula, a tour that is not a tour, a cost that does not
    match its own tour, or a satisfiability claim with no model behind it. The
    harness records the row as an error and keeps the rest of the table, because
    one broken plugin is not a reason to lose the run.
    """


@dataclass(frozen=True)
class SATSolution:
    """A SAT answer. ``satisfiable`` is None when an incomplete search found nothing."""

    satisfiable: bool | None
    model: dict[int, bool] | None
    proven: bool


@dataclass(frozen=True)
class TSPSolution:
    """A TSP answer: a tour cost and the tour itself, or neither when none was found."""

    cost: float | None
    tour: list[int] | None
    proven_optimal: bool


class SATSolver(Protocol):
    """A SAT solver the harness can time."""

    name: str
    max_size: int | None

    def solve(self, clauses: Clauses) -> SATSolution: ...


class TSPSolver(Protocol):
    """A TSP solver the harness can time."""

    name: str
    max_size: int | None

    def solve(self, matrix: Matrix) -> TSPSolution: ...


class BuiltinSATSolver:
    """Wrap one of np-lab's SAT functions in the harness interface."""

    def __init__(
        self,
        name: str,
        solve_fn: Callable[[Clauses], dict[int, bool] | None],
        proven: bool = True,
        max_size: int | None = None,
    ) -> None:
        self.name = name
        self.max_size = max_size
        self._solve_fn = solve_fn
        self._proven = proven

    def solve(self, clauses: Clauses) -> SATSolution:
        model = self._solve_fn(clauses)
        if model is not None:
            if not check_sat(clauses, model):
                raise ValueError(f"{self.name} returned a model that does not satisfy the formula")
            # A model that checks out is a proof of satisfiability, whoever found it.
            return SATSolution(satisfiable=True, model=model, proven=True)
        if self._proven:
            return SATSolution(satisfiable=False, model=None, proven=True)
        return SATSolution(satisfiable=None, model=None, proven=False)


class BuiltinTSPSolver:
    """Wrap one of np-lab's TSP functions in the harness interface."""

    def __init__(
        self,
        name: str,
        solve_fn: Callable[[Matrix], tuple[float, list[int]]],
        proven: bool = True,
        max_size: int | None = None,
    ) -> None:
        self.name = name
        self.max_size = max_size
        self._solve_fn = solve_fn
        self._proven = proven

    def solve(self, matrix: Matrix) -> TSPSolution:
        cost, tour = self._solve_fn(matrix)
        if not is_valid_tour(matrix, tour):
            raise ValueError(f"{self.name} returned an invalid tour")
        if abs(tour_cost(matrix, tour) - cost) > 1e-9:
            raise ValueError(f"{self.name} returned a cost that does not match its tour")
        return TSPSolution(cost=cost, tour=list(tour), proven_optimal=self._proven)


@dataclass(frozen=True)
class Row:
    """One line of the results table.

    ``evidence`` says what backs ``answer``: ``"witness verified"`` for a satisfiable
    answer whose assignment the harness checked against the formula, ``"solver verdict"``
    for an answer that is only the producing program's own claim, ``"none"`` for a
    heuristic answer or for no answer at all, ``"error"`` for a plugin that failed,
    and ``"conflict"`` for a plugin whose proven claim contradicts a proven answer
    another solver already gave.
    """

    family: str
    size: int
    solver: str
    seconds: float
    answer: str
    evidence: str


def timed(solve: Callable[[], object]) -> tuple[object, float]:
    """Run ``solve`` once and return its result with the wall-clock seconds it took."""
    start = time.perf_counter()
    result = solve()
    return result, time.perf_counter() - start


def run_sat(family: str, clauses: Clauses, size: int, solvers: Sequence[SATSolver]) -> list[Row]:
    """Time every solver that fits ``size`` on one SAT instance.

    Two proven solvers that disagree raise ``ValueError``: on one instance at
    most one of them can be right, so a disagreement is a bug in the harness or
    in a solver, never a benchmark result.
    """
    rows: list[Row] = []
    proven_answer: str | None = None
    for solver in solvers:
        if solver.max_size is not None and size > solver.max_size:
            continue
        try:
            result, seconds = timed(partial(solver.solve, clauses))
        except PluginFailure as failure:
            _report_plugin_failure(failure)
            rows.append(Row(family, size, solver.name, 0.0, "error", "none"))
            continue
        solution = _as_sat_solution(result)
        answer = "unknown" if solution.satisfiable is None else ("SAT" if solution.satisfiable else "UNSAT")
        if solution.satisfiable is True and solution.model is not None and not check_sat(clauses, solution.model):
            raise ValueError(f"{family} size {size}: {solver.name} returned a model that does not satisfy the formula")
        if solution.proven and answer != "unknown":
            if proven_answer is not None and answer != proven_answer:
                if _is_plugin(solver):
                    rows.append(Row(family, size, solver.name, seconds, answer, "conflict"))
                    continue
                raise ValueError(
                    f"{family} size {size}: {solver.name} says {answer} "
                    f"but another proven solver says {proven_answer}"
                )
            proven_answer = answer
        rows.append(Row(family, size, solver.name, seconds, answer, _sat_evidence(solution)))
    return rows


def run_tsp(family: str, matrix: Matrix, solvers: Sequence[TSPSolver]) -> list[Row]:
    """Time every solver that fits ``len(matrix)`` on one TSP instance."""
    rows: list[Row] = []
    size = len(matrix)
    proven_cost: str | None = None
    for solver in solvers:
        if solver.max_size is not None and size > solver.max_size:
            continue
        try:
            result, seconds = timed(partial(solver.solve, matrix))
        except PluginFailure as failure:
            _report_plugin_failure(failure)
            rows.append(Row(family, size, solver.name, 0.0, "error", "none"))
            continue
        solution = _as_tsp_solution(result)
        if solution.tour is not None and not is_valid_tour(matrix, solution.tour):
            raise ValueError(f"{family} size {size}: {solver.name} returned an invalid tour")
        answer = "none" if solution.cost is None else f"{solution.cost:g}"
        evidence = "solver verdict" if solution.proven_optimal else "none"
        if solution.proven_optimal:
            if proven_cost is not None and answer != proven_cost:
                if _is_plugin(solver):
                    rows.append(Row(family, size, solver.name, seconds, answer, "conflict"))
                    continue
                raise ValueError(
                    f"{family} size {size}: {solver.name} proves {answer} "
                    f"but another proven solver proves {proven_cost}"
                )
            proven_cost = answer
        rows.append(Row(family, size, solver.name, seconds, answer, evidence))
    return rows


def _is_plugin(solver: object) -> bool:
    """True for a solver that came from outside np-lab (see :mod:`nplab.plugins`)."""
    return bool(getattr(solver, "is_plugin", False))


def _report_plugin_failure(failure: PluginFailure) -> None:
    """Say why a plugin row is an error, on stderr, without losing the rest of the table."""
    print(f"plugin failed: {failure}", file=sys.stderr)


def _as_sat_solution(result: object) -> SATSolution:
    if not isinstance(result, SATSolution):
        raise TypeError(f"a SAT solver must return SATSolution, got {type(result).__name__}")
    return result


def _as_tsp_solution(result: object) -> TSPSolution:
    if not isinstance(result, TSPSolution):
        raise TypeError(f"a TSP solver must return TSPSolution, got {type(result).__name__}")
    return result


def _sat_evidence(solution: SATSolution) -> str:
    """What backs a SAT answer: a checked model, a complete solver's verdict, or nothing."""
    if solution.satisfiable is None:
        return "none"
    if solution.satisfiable is True and solution.model is not None:
        return "witness verified"
    if solution.proven:
        return "solver verdict"
    return "none"


def machine_info() -> dict[str, str]:
    """The facts a reader needs to judge the timings: machine, Python, CPU count."""
    return {
        "machine": platform.platform(),
        "processor": platform.processor() or platform.machine(),
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "cpu_count": str(os.cpu_count() or 1),
    }


def benchmark_header(info: dict[str, str] | None = None) -> str:
    """The paragraph above the table: machine, method, and what the columns mean."""
    info = info if info is not None else machine_info()
    return (
        "Every number below was produced by one command, `python benchmarks/bench.py`, on one "
        f"machine: {info['machine']}, {info['processor']}, {info['cpu_count']} CPUs, "
        f"Python {info['python']} ({info['implementation']}). Each cell is a single run of one "
        "solver on one instance, timed with `time.perf_counter()`, so expect small variation "
        "between runs and larger differences on other hardware. Regenerate the table on your own "
        "machine with that command; `--quick` runs a small subset in a few seconds.\n\n"
        '"Answer evidence" says what backs each answer, and it is not the same thing everywhere. '
        "`witness verified` is a satisfiable answer whose assignment the harness checked against "
        "the formula itself, so it is confirmed independently of the solver that found it. "
        "`solver verdict` is the producing program's own claim, which np-lab does not check: for an "
        "unsatisfiable answer a complete solver said so, and no refutation is exported or verified; "
        "for a TSP cost the tour came either from an algorithm that is exact on that instance "
        "(brute force, Held-Karp) or from CP-SAT reporting an optimal status before its time limit. "
        "`none` means no claim at all: a heuristic tour that may be bettered, or `unknown` from an "
        "incomplete search that ran out of its budget. np-lab implements no certificate checking.\n"
    )


def format_markdown(
    rows: Sequence[Row],
    info: dict[str, str] | None = None,
    extra: dict[str, str] | None = None,
) -> str:
    """Render rows as a Markdown table, optionally followed by extra notes."""
    del info  # kept for symmetry with benchmark_header; the header carries the machine facts
    lines = [
        "| Instance family | Size | Solver | Time (s) | Answer | Answer evidence |",
        "| --- | ---: | --- | ---: | ---: | :---: |",
    ]
    for row in rows:
        lines.append(
            f"| {row.family} | {row.size} | {row.solver} | {row.seconds:.3f} | {row.answer} | {row.evidence} |"
        )
    text = "\n".join(lines) + "\n"
    if extra:
        text += "\n" + "\n".join(f"- **{key}**: {value}" for key, value in extra.items()) + "\n"
    return text
