"""Bring your own solver: put a solver np-lab does not own into the same comparison.

np-lab's benchmark is only worth something if it can include solvers it does not
own. A plugin is a small object: a name, the problem it answers (``"sat"`` or
``"tsp"``), a callable, and one honest declaration, ``complete``, which says
whether it claims answers for the whole instance (an unsatisfiable verdict, an
optimal tour) or only offers what it found.

    from nplab.benchmark import SATSolution
    from nplab.plugins import PluginSolver, register

    def solve(clauses):
        return SATSolution(satisfiable=True, model={1: True}, proven=False)

    register(PluginSolver(name="my-sat", problem="sat", solve_fn=solve, complete=False))

Or, for a package other people install, declare an entry point and it is found
automatically:

    [project.entry-points."nplab.solvers"]
    my-sat = "my_package:make_solvers"

where ``make_solvers()`` returns one :class:`PluginSolver` or a list of them.

What the harness will not take on trust
---------------------------------------
A plugin cannot talk its way into the ``witness verified`` column, and it cannot
claim a proof the harness has no way to check:

- A SAT answer that says satisfiable must come with a model, and the wrapper
  checks that model against the formula before the harness sees it. A wrong
  model raises :class:`PluginFailure`; the row becomes an error, not a result.
- An unsatisfiable answer, or a TSP ``proven_optimal``, is kept only when the
  plugin declared itself ``complete``. Otherwise it is downgraded to no answer
  at all, because an incomplete search proves nothing.
- A TSP tour is checked for validity and its cost is recomputed from the tour.
  A cost that does not match its own tour raises :class:`PluginFailure`.
- A plugin that claims a proven answer which contradicts an answer another
  proven solver already gave gets the evidence ``conflict`` and does not stop
  the run. For np-lab's own solvers the same disagreement still raises, because
  there it is a bug rather than a plugin being wrong.

Nothing here reads an evidence label from a plugin: the column is computed by
the harness from what it could check, every time.
"""
from __future__ import annotations

import importlib.metadata
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from .benchmark import PluginFailure, SATSolution, TSPSolution
from .sat import check_sat
from .tsp import is_valid_tour, tour_cost

__all__ = [
    "ENTRY_POINT_GROUP",
    "PROBLEMS",
    "PluginFailure",
    "PluginSolver",
    "clear",
    "discover",
    "load",
    "register",
    "registered",
]

ENTRY_POINT_GROUP = "nplab.solvers"
PROBLEMS = ("sat", "tsp")

_REGISTRY: dict[str, list[PluginSolver]] = {problem: [] for problem in PROBLEMS}


@dataclass
class PluginSolver:
    """A solver contributed from outside np-lab.

    ``solve_fn`` takes the clauses for a SAT plugin or the distance matrix for a
    TSP plugin and returns :class:`nplab.benchmark.SATSolution` or
    :class:`nplab.benchmark.TSPSolution`. ``complete`` is the plugin's own claim
    that it answers for every instance; the harness believes that claim only far
    enough to print ``solver verdict`` next to it.
    """

    name: str
    problem: str
    solve_fn: Callable[[Any], Any]
    complete: bool = False
    max_size: int | None = None

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("a plugin needs a name for the table")
        if self.problem not in PROBLEMS:
            raise ValueError(f"unknown problem {self.problem!r}; choose from {PROBLEMS}")
        if not callable(self.solve_fn):
            raise TypeError("solve_fn must be callable")

    @property
    def is_plugin(self) -> bool:
        """The harness uses this to report a bad claim instead of raising on it."""
        return True

    def solve(self, instance: Any) -> SATSolution | TSPSolution:
        """Run the plugin and return a result the harness can trust as far as it goes."""
        try:
            raw = self.solve_fn(instance)
        except Exception as exc:  # a plugin is other people's code; it must not stop the table
            raise PluginFailure(f"{self.name}: {type(exc).__name__}: {exc}") from exc
        if self.problem == "sat":
            return self._normalize_sat(instance, raw)
        return self._normalize_tsp(instance, raw)

    def _normalize_sat(self, clauses: Any, raw: Any) -> SATSolution:
        if not isinstance(raw, SATSolution):
            raise PluginFailure(f"{self.name}: a SAT plugin must return SATSolution, got {type(raw).__name__}")
        if raw.satisfiable is True:
            if raw.model is None:
                raise PluginFailure(f"{self.name}: says satisfiable but returned no model to check")
            if not check_sat(clauses, raw.model):
                raise PluginFailure(f"{self.name}: returned a model that does not satisfy the formula")
            # A model the harness checked is a proof of satisfiability whoever found it.
            return SATSolution(satisfiable=True, model=raw.model, proven=True)
        if raw.satisfiable is False:
            if self.complete:
                return SATSolution(satisfiable=False, model=None, proven=True)
            # An incomplete search cannot prove unsatisfiability, whatever it says.
            return SATSolution(satisfiable=None, model=None, proven=False)
        return SATSolution(satisfiable=None, model=None, proven=False)

    def _normalize_tsp(self, matrix: Any, raw: Any) -> TSPSolution:
        if not isinstance(raw, TSPSolution):
            raise PluginFailure(f"{self.name}: a TSP plugin must return TSPSolution, got {type(raw).__name__}")
        if raw.cost is None or raw.tour is None:
            return TSPSolution(cost=None, tour=None, proven_optimal=False)
        if not is_valid_tour(matrix, raw.tour):
            raise PluginFailure(f"{self.name}: returned an invalid tour")
        recomputed = tour_cost(matrix, raw.tour)
        if abs(recomputed - float(raw.cost)) > 1e-9:
            raise PluginFailure(f"{self.name}: returned cost {raw.cost} for a tour that costs {recomputed}")
        return TSPSolution(cost=float(raw.cost), tour=list(raw.tour), proven_optimal=bool(raw.proven_optimal) and self.complete)


def register(*solvers: PluginSolver) -> None:
    """Add plugins to the registry the harness reads."""
    for solver in solvers:
        if not isinstance(solver, PluginSolver):
            raise TypeError("register() takes PluginSolver instances")
        if any(existing.name == solver.name for existing in _REGISTRY[solver.problem]):
            raise ValueError(f"a plugin named {solver.name!r} is already registered for {solver.problem}")
        _REGISTRY[solver.problem].append(solver)


def registered(problem: str) -> list[PluginSolver]:
    """The plugins registered for one problem, in registration order."""
    if problem not in PROBLEMS:
        raise ValueError(f"unknown problem {problem!r}; choose from {PROBLEMS}")
    return list(_REGISTRY[problem])


def clear() -> None:
    """Forget every registered plugin. Tests use this; nothing else should need it."""
    for problem in PROBLEMS:
        _REGISTRY[problem].clear()


def discover() -> list[str]:
    """Load every installed package that declares an ``nplab.solvers`` entry point.

    Returns the names of the plugins that loaded. A package that fails to import
    or returns something other than a :class:`PluginSolver` is skipped, so one
    broken plugin cannot stop the table being produced.
    """
    loaded: list[str] = []
    try:
        entry_points = importlib.metadata.entry_points(group=ENTRY_POINT_GROUP)
    except Exception:
        return loaded
    for entry_point in entry_points:
        try:
            produced = entry_point.load()
            produced = produced() if callable(produced) else produced
        except Exception:
            continue
        candidates = produced if isinstance(produced, (list, tuple)) else [produced]
        for candidate in candidates:
            if not isinstance(candidate, PluginSolver):
                continue
            if any(existing.name == candidate.name for existing in _REGISTRY[candidate.problem]):
                continue
            register(candidate)
            loaded.append(candidate.name)
    return loaded


def load(problem: str) -> list[PluginSolver]:
    """Discover installed plugins, then return every plugin for one problem."""
    discover()
    return registered(problem)
