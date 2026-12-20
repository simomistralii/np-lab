"""Tests for the bring-your-own-solver interface.

The point of these is not that a plugin can be plugged in. It is that a plugin
cannot buy itself a better evidence column than it earned: a model has to check
out against the formula, a proof claim only counts if the plugin declared itself
complete, and a claim that contradicts a proven answer is marked, not believed.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from nplab.benchmark import SATSolution, TSPSolution, run_sat, run_tsp
from nplab.plugins import PluginFailure, PluginSolver, clear, discover, load, register, registered
from nplab.sat import dpll
from nplab.tsp import tsp_held_karp


@pytest.fixture(autouse=True)
def _empty_registry():
    clear()
    yield
    clear()


SAT_CLAUSES = [[1, 2], [-1, 2], [-2, 1]]
TSP_MATRIX = [[0, 1, 2], [1, 0, 1], [2, 1, 0]]


def _sat_plugin(name, result, complete=False):
    return PluginSolver(name=name, problem="sat", solve_fn=lambda clauses: result, complete=complete)


def _tsp_plugin(name, result, complete=False):
    return PluginSolver(name=name, problem="tsp", solve_fn=lambda matrix: result, complete=complete)


# --- what a plugin is allowed to claim -------------------------------------------------


def test_a_checked_model_earns_witness_verified():
    plugin = _sat_plugin("good", SATSolution(satisfiable=True, model={1: True, 2: True}, proven=False))
    rows = run_sat("f", SAT_CLAUSES, 2, [plugin])
    assert rows[0].answer == "SAT"
    assert rows[0].evidence == "witness verified"


def test_a_wrong_model_is_an_error_not_a_result():
    plugin = _sat_plugin("liar", SATSolution(satisfiable=True, model={1: False, 2: False}, proven=True))
    rows = run_sat("f", SAT_CLAUSES, 2, [plugin])
    assert rows[0].answer == "error"
    assert rows[0].evidence == "none"


def test_satisfiable_without_a_model_is_an_error():
    plugin = _sat_plugin("empty", SATSolution(satisfiable=True, model=None, proven=True))
    rows = run_sat("f", SAT_CLAUSES, 2, [plugin])
    assert rows[0].answer == "error"
    assert rows[0].evidence == "none"


def test_an_incomplete_plugin_cannot_prove_unsatisfiable():
    plugin = _sat_plugin("heuristic", SATSolution(satisfiable=False, model=None, proven=True), complete=False)
    rows = run_sat("f", SAT_CLAUSES, 2, [plugin])
    assert rows[0].answer == "unknown"
    assert rows[0].evidence == "none"


def test_a_complete_plugin_gets_a_solver_verdict_and_no_more():
    plugin = _sat_plugin("complete", SATSolution(satisfiable=False, model=None, proven=True), complete=True)
    rows = run_sat("f", SAT_CLAUSES, 2, [plugin])
    assert rows[0].answer == "UNSAT"
    assert rows[0].evidence == "solver verdict"


def test_a_tsp_plugin_cannot_claim_optimality_unless_it_is_complete():
    tour = [0, 1, 2, 0]
    incomplete = _tsp_plugin("heur", TSPSolution(cost=4.0, tour=tour, proven_optimal=True), complete=False)
    rows = run_tsp("t", TSP_MATRIX, [incomplete])
    assert rows[0].answer == "4"
    assert rows[0].evidence == "none"

    clear()
    complete = _tsp_plugin("exact", TSPSolution(cost=4.0, tour=tour, proven_optimal=True), complete=True)
    rows = run_tsp("t", TSP_MATRIX, [complete])
    assert rows[0].evidence == "solver verdict"


def test_a_tsp_plugin_with_a_cost_that_does_not_match_its_tour_is_an_error():
    plugin = _tsp_plugin("wrong-cost", TSPSolution(cost=99.0, tour=[0, 1, 2, 0], proven_optimal=False))
    rows = run_tsp("t", TSP_MATRIX, [plugin])
    assert rows[0].answer == "error"


def test_a_tsp_plugin_with_an_invalid_tour_is_an_error():
    plugin = _tsp_plugin("bad-tour", TSPSolution(cost=0.0, tour=[0, 0, 0], proven_optimal=False))
    rows = run_tsp("t", TSP_MATRIX, [plugin])
    assert rows[0].answer == "error"


def test_a_plugin_that_raises_becomes_one_error_row_and_the_table_continues():
    def boom(clauses):
        raise RuntimeError("no solver here")

    broken = PluginSolver(name="boom", problem="sat", solve_fn=boom)
    rows = run_sat("f", SAT_CLAUSES, 2, [broken, _sat_plugin("good", SATSolution(True, {1: True, 2: True}, True))])
    assert [row.answer for row in rows] == ["error", "SAT"]
    assert rows[1].evidence == "witness verified"


def test_a_plugin_claiming_a_proven_answer_that_contradicts_ours_is_marked_not_believed():
    from nplab.benchmark import BuiltinSATSolver

    ours = BuiltinSATSolver("np-lab:dpll", dpll)
    plugin = _sat_plugin("liar", SATSolution(satisfiable=False, model=None, proven=True), complete=True)
    rows = run_sat("f", SAT_CLAUSES, 2, [ours, plugin])
    assert rows[0].answer == "SAT"
    assert rows[0].evidence == "witness verified"
    assert rows[1].answer == "UNSAT"
    assert rows[1].evidence == "conflict"


def test_a_plugin_contradicting_a_proven_tsp_answer_is_marked_not_believed():
    from nplab.benchmark import BuiltinTSPSolver

    # Two disjoint pairs: the tour 0-1-2-3-0 costs 20, the tour 0-2-1-3-0 costs 36.
    matrix = [[0, 1, 9, 9], [1, 0, 9, 9], [9, 9, 0, 1], [9, 9, 1, 0]]
    ours = BuiltinTSPSolver("np-lab:held-karp", tsp_held_karp)
    plugin = _tsp_plugin("liar", TSPSolution(cost=36.0, tour=[0, 2, 1, 3, 0], proven_optimal=True), complete=True)
    rows = run_tsp("t", matrix, [ours, plugin])
    assert rows[0].answer == "20"
    assert rows[0].evidence == "solver verdict"
    assert rows[1].answer == "36"
    assert rows[1].evidence == "conflict"


def test_the_evidence_column_is_computed_by_the_harness_not_read_from_the_plugin():
    """A plugin has no evidence field to set, and its own ``proven`` flags do not travel."""
    plugin = _sat_plugin("hopeful", SATSolution(satisfiable=False, model=None, proven=True), complete=False)
    assert not hasattr(plugin, "evidence")
    rows = run_sat("f", SAT_CLAUSES, 2, [plugin])
    assert rows[0].evidence == "none"


# --- the registry ----------------------------------------------------------------------


def test_register_and_load_round_trip():
    plugin = _sat_plugin("mine", SATSolution(satisfiable=True, model={1: True, 2: True}, proven=False))
    register(plugin)
    assert registered("sat") == [plugin]
    assert registered("tsp") == []
    assert load("sat") == [plugin]


def test_registering_the_same_name_twice_is_refused():
    register(_sat_plugin("mine", SATSolution(satisfiable=None, model=None, proven=False)))
    with pytest.raises(ValueError, match="already registered"):
        register(_sat_plugin("mine", SATSolution(satisfiable=None, model=None, proven=False)))


def test_a_plugin_needs_a_known_problem_and_a_name():
    with pytest.raises(ValueError, match="unknown problem"):
        PluginSolver(name="x", problem="qbf", solve_fn=lambda instance: None)
    with pytest.raises(ValueError, match="needs a name"):
        PluginSolver(name="", problem="sat", solve_fn=lambda instance: None)
    with pytest.raises(TypeError, match="callable"):
        PluginSolver(name="x", problem="sat", solve_fn="not a function")  # type: ignore[arg-type]


def test_a_plugin_with_a_max_size_is_skipped_on_larger_instances():
    plugin = _sat_plugin("small-only", SATSolution(True, {1: True, 2: True}, True))
    plugin.max_size = 1
    assert run_sat("f", SAT_CLAUSES, 2, [plugin]) == []


def test_discover_loads_an_installed_entry_point(monkeypatch):
    class FakeEntryPoint:
        name = "from-a-package"

        def load(self):
            return lambda: _sat_plugin("from-a-package", SATSolution(True, {1: True, 2: True}, True))

    monkeypatch.setattr("importlib.metadata.entry_points", lambda group=None: [FakeEntryPoint()])
    assert discover() == ["from-a-package"]
    assert [solver.name for solver in registered("sat")] == ["from-a-package"]


def test_discover_skips_a_broken_entry_point(monkeypatch):
    class Broken:
        name = "broken"

        def load(self):
            raise ImportError("this package is not installed properly")

    class NotAPlugin:
        name = "odd"

        def load(self):
            return lambda: "not a plugin"

    monkeypatch.setattr("importlib.metadata.entry_points", lambda group=None: [Broken(), NotAPlugin()])
    assert discover() == []
    assert registered("sat") == []


def test_a_failure_carries_the_plugin_name_and_the_reason():
    def boom(matrix):
        raise ZeroDivisionError("division by zero")

    plugin = PluginSolver(name="boom", problem="tsp", solve_fn=boom)
    with pytest.raises(PluginFailure, match="boom: ZeroDivisionError"):
        plugin.solve(TSP_MATRIX)


def test_the_documented_ortools_example_runs():
    """The worked example in docs/plugins.md is executed, so the page cannot rot."""
    pytest.importorskip("ortools")
    root = Path(__file__).resolve().parent.parent
    text = (root / "docs" / "plugins.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```python\n(.*?)```", text, re.S)
    assert len(blocks) >= 3
    namespace: dict = {}
    for block in blocks:
        exec(block, namespace)

    plugin = next(solver for solver in registered("tsp") if solver.name == "ortools:cpsat-plugin")
    matrix = [[0, 1, 9, 9], [1, 0, 9, 9], [9, 9, 0, 1], [9, 9, 1, 0]]
    rows = run_tsp("t", matrix, [plugin])
    assert rows[0].answer == "20"
    assert rows[0].evidence == "solver verdict"
