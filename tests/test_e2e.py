"""End-to-end workflows: the installed command, real files in, answers checked out.

The other test files call ``nplab.__main__.main`` in-process and mostly look for a word
in the output. These tests run the program the way a user does, in a fresh interpreter,
and check every answer it prints against the instance it was given: a SAT assignment
must satisfy the formula, a tour must be a valid tour of that cost, a cover must cover.
They also run the documented pipelines (generate, write a file, solve, reduce, solve
again) and the benchmark and verifier scripts, including the runs that must fail.
"""
from __future__ import annotations

import importlib
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import nplab
from nplab import (
    TSPLIBInstance,
    brute_force_sat,
    check_sat,
    dpll,
    is_hamiltonian_cycle,
    is_independent_set,
    is_proper_coloring,
    is_set_cover,
    is_valid_knapsack,
    is_valid_subset,
    is_valid_tour,
    is_vertex_cover,
    random_euclidean,
    random_ksat,
    tour_cost,
    tsp_held_karp,
    tsp_two_opt,
    write_dimacs_cnf,
    write_tsplib,
)
from nplab.families import pigeonhole, planted_ksat, xor_chain

ROOT = Path(__file__).resolve().parent.parent
BENCHMARKS = ROOT / "benchmarks"


def run_cli(*args, cwd=None):
    """Run ``python -m nplab`` in a fresh interpreter, as a user would."""
    return subprocess.run(
        [sys.executable, "-m", "nplab", *map(str, args)],
        capture_output=True, text=True, timeout=120, cwd=cwd, check=False,
    )


def run_json(*args):
    """Run the CLI with --json; return (exit code, parsed result)."""
    r = run_cli("--json", *args)
    assert r.stderr == "", r.stderr
    lines = r.stdout.splitlines()
    assert len(lines) == 1, "--json prints exactly one line"
    return r.returncode, json.loads(lines[0])


def model_from_literals(literals):
    return {abs(v): v > 0 for v in literals}


def edge_arg(edges):
    return ",".join(f"{u}-{v}" for u, v in edges)


# --- The installed console script -----------------------------------------------------------

def console_script():
    name = "nplab.exe" if os.name == "nt" else "nplab"
    path = shutil.which(name, path=str(Path(sys.executable).parent)) or shutil.which(name)
    if path is None:
        pytest.skip("the nplab console script is not installed (run `pip install -e .`)")
    return path


def test_console_script_reports_version_and_exit_codes(tmp_path):
    """`pip install` puts an `nplab` command on PATH; its exit codes must reach the shell."""
    exe = console_script()
    r = subprocess.run([exe, "--version"], capture_output=True, text=True, check=False)
    assert r.returncode == 0 and r.stdout.strip() == nplab.__version__

    sat, unsat = tmp_path / "sat.cnf", tmp_path / "unsat.cnf"
    write_dimacs_cnf([[1, 2], [-1, 2]], sat)
    write_dimacs_cnf(pigeonhole(2), unsat)
    codes = {
        "sat": subprocess.run([exe, "sat", str(sat)], capture_output=True, check=False).returncode,
        "unsat": subprocess.run([exe, "sat", str(unsat)], capture_output=True, check=False).returncode,
        "error": subprocess.run([exe, "sat", str(tmp_path / "missing.cnf")],
                                capture_output=True, check=False).returncode,
    }
    assert codes == {"sat": 0, "unsat": 1, "error": 2}


# --- SAT: generate, write DIMACS, solve, check the printed assignment -----------------------

@pytest.mark.parametrize("seed", range(4))
def test_sat_assignment_printed_by_the_cli_satisfies_the_file(tmp_path, seed):
    clauses, _ = planted_ksat(25, 100, seed=seed)
    path = tmp_path / "planted.cnf"
    write_dimacs_cnf(clauses, path)

    r = run_cli("sat", path)
    assert r.returncode == 0, r.stderr
    verdict, model_line = r.stdout.splitlines()
    assert verdict == "SAT"
    literals = [int(x) for x in model_line.split()]
    assert literals[-1] == 0, "the model line is DIMACS style, terminated by 0"
    assert check_sat(clauses, model_from_literals(literals[:-1]))

    code, data = run_json("sat", path)
    assert code == 0 and data["status"] == "SAT" and data["solver"] == "dpll"
    assert check_sat(clauses, model_from_literals(data["answer"]))
    assert "evidence" not in data, "a complete solver's answer carries no heuristic disclaimer"


@pytest.mark.parametrize("clauses", [pigeonhole(3), xor_chain(9, satisfiable=False)],
                         ids=["pigeonhole", "xor_chain"])
def test_sat_unsatisfiable_file_is_reported_unsat_with_exit_1(tmp_path, clauses):
    path = tmp_path / "unsat.cnf"
    write_dimacs_cnf(clauses, path)
    r = run_cli("sat", path)
    assert (r.returncode, r.stdout.strip()) == (1, "UNSAT")
    code, data = run_json("sat", path)
    assert code == 1 and data["status"] == "UNSAT" and data["answer"] is None


def test_sat_local_search_finds_a_checked_model(tmp_path):
    clauses, _ = planted_ksat(20, 60, seed=7)
    path = tmp_path / "planted.cnf"
    write_dimacs_cnf(clauses, path)

    r = run_cli("sat", path, "--local-search")
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert lines[0] == "SAT"
    assert check_sat(clauses, model_from_literals(int(x) for x in lines[1].split()[:-1]))

    code, data = run_json("sat", path, "--local-search")
    assert code == 0 and data["solver"] == "walksat" and data["status"] == "SAT"
    assert check_sat(clauses, model_from_literals(data["answer"]))
    assert "no optimality claim" in data["evidence"]


def test_sat_local_search_never_claims_unsat(tmp_path):
    """WalkSAT is incomplete: on an unsatisfiable file it must say UNKNOWN (exit 2), never UNSAT."""
    path = tmp_path / "unsat.cnf"
    write_dimacs_cnf(pigeonhole(2), path)
    r = run_cli("sat", path, "--local-search")
    assert r.returncode == 2
    assert r.stdout.startswith("UNKNOWN") and "UNSAT" not in r.stdout
    code, data = run_json("sat", path, "--local-search")
    assert code == 2 and data["status"] == "UNKNOWN" and data["answer"] is None


def test_sat_empty_formula_prints_a_well_formed_model_line(tmp_path):
    path = tmp_path / "empty.cnf"
    path.write_text("p cnf 0 0\n")
    r = run_cli("sat", path)
    assert r.returncode == 0
    assert r.stdout.splitlines() == ["SAT", "0"]


# --- Reduction pipeline: 3-SAT file -> CLI reduction -> CLI independent set ------------------

ALL_EIGHT = [[a * 1, b * 2, c * 3] for a in (1, -1) for b in (1, -1) for c in (1, -1)]


@pytest.mark.parametrize(
    "clauses",
    [
        ALL_EIGHT,  # every assignment of three variables is ruled out: unsatisfiable
        ALL_EIGHT[:-1],  # one clause removed: exactly one model left
        *(random_ksat(3, 5 + s, k=3, seed=s) for s in range(3)),
    ],
    ids=["all-eight-unsat", "seven-of-eight", "random-0", "random-1", "random-2"],
)
def test_reduction_output_feeds_the_independent_set_command(tmp_path, clauses):
    """The documented reduction, run as commands: its answer must match the SAT solver's."""
    path = tmp_path / "f.cnf"
    write_dimacs_cnf(clauses, path)

    code, reduced = run_json("reductions", "sat3-is", path)
    assert code == 0 and reduced["problem"] == "reductions"
    graph = reduced["answer"]
    edges = [tuple(e) for e in graph["edges"]]

    is_code, independent = run_json("independent-set", "--n", graph["n"],
                                    "--edges", edge_arg(edges), "--k", graph["k"])
    sat_code, _ = run_json("sat", path)
    satisfiable = brute_force_sat(clauses) is not None
    assert (sat_code == 0) == satisfiable
    assert (is_code == 0) == satisfiable, "independent set of size k exists iff the formula is satisfiable"
    if satisfiable:
        chosen = independent["answer"]
        assert is_independent_set(edges, chosen) and len(chosen) >= graph["k"]
    else:
        assert independent["status"] == "not found" and independent["answer"] is None


# --- TSP: write TSPLIB, solve with every solver, check tours and evidence --------------------

def test_tsp_file_through_every_solver_gives_valid_tours_and_honest_evidence(tmp_path):
    coords = [(0, 0), (10, 0), (20, 5), (15, 15), (5, 12), (0, 7), (8, 4), (12, 9)]
    instance = TSPLIBInstance.from_coords(coords, name="eight")
    path = tmp_path / "eight.tsp"
    write_tsplib(instance, path)
    matrix = instance.distance_matrix()
    optimum = tsp_held_karp(matrix)[0]

    for solver in ("held-karp", "brute-force", "nearest-neighbor", "two-opt"):
        code, data = run_json("tsp", "--file", path, "--solver", solver)
        assert code == 0 and data["solver"] == solver
        tour = data["answer"]
        assert is_valid_tour(matrix, tour)
        assert tour_cost(matrix, tour) == data["objective"]
        if solver in ("held-karp", "brute-force"):
            assert data["objective"] == optimum
            assert "evidence" not in data
        else:
            assert data["objective"] >= optimum
            assert data["evidence"] == "heuristic; no optimality claim"


def test_tsp_random_instance_json_matches_the_library(tmp_path):
    code, data = run_json("tsp", "--n", 9, "--seed", 4)
    matrix = random_euclidean(9, 4)
    assert code == 0 and data["solver"] == "held-karp"
    assert data["objective"] == tsp_held_karp(matrix)[0]
    assert is_valid_tour(matrix, data["answer"]) and tour_cost(matrix, data["answer"]) == data["objective"]


# --- Every other command: the --json answer is checked against the instance ------------------

PETERSEN = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 0), (0, 5), (1, 6), (2, 7), (3, 8), (4, 9),
            (5, 7), (7, 9), (9, 6), (6, 8), (8, 5)]


def test_graph_commands_answers_are_valid_on_the_petersen_graph():
    e = edge_arg(PETERSEN)
    code, vc = run_json("vertex-cover", "--n", 10, "--edges", e)
    assert code == 0 and is_vertex_cover(PETERSEN, vc["answer"]) and vc["objective"] == 6

    code, ind = run_json("independent-set", "--n", 10, "--edges", e)
    assert code == 0 and is_independent_set(PETERSEN, ind["answer"]) and ind["objective"] == 4

    code, cl = run_json("clique", "--n", 10, "--edges", e)
    assert code == 0 and cl["objective"] == 2
    u, v = cl["answer"]
    assert (u, v) in PETERSEN or (v, u) in PETERSEN

    code, col = run_json("coloring", "--n", 10, "--edges", e)
    assert code == 0 and col["objective"] == 3 and is_proper_coloring(PETERSEN, col["answer"])
    assert max(col["answer"]) < 3

    # The Petersen graph is the classic graph with no Hamiltonian cycle.
    code, ham = run_json("hamiltonian", "--n", 10, "--edges", e)
    assert code == 1 and ham["status"] == "not found" and ham["answer"] is None


@pytest.mark.parametrize(("command", "k"), [("vertex-cover", 5), ("independent-set", 5), ("clique", 3)])
def test_graph_commands_with_an_unreachable_k_fail_with_exit_1(command, k):
    code, data = run_json(command, "--n", 10, "--edges", edge_arg(PETERSEN), "--k", k)
    assert code == 1 and data["status"] == "not found" and data["answer"] is None


def test_coloring_with_too_few_colors_fails_with_exit_1():
    code, data = run_json("coloring", "--n", 10, "--edges", edge_arg(PETERSEN), "--k", 2)
    assert code == 1 and data["answer"] is None


def test_hamiltonian_cycle_answer_is_a_real_cycle():
    cube = [(0, 1), (1, 3), (3, 2), (2, 0), (4, 5), (5, 7), (7, 6), (6, 4), (0, 4), (1, 5), (2, 6), (3, 7)]
    code, data = run_json("hamiltonian", "--n", 8, "--edges", edge_arg(cube))
    assert code == 0 and is_hamiltonian_cycle(8, cube, data["answer"])


def test_subset_knapsack_and_set_cover_answers_are_valid():
    nums = [3, 34, 4, 12, 5, 2]
    code, data = run_json("subset-sum", *nums, "--target", 9)
    assert code == 0 and is_valid_subset(nums, data["answer"], 9)

    items = [(5, 10), (4, 40), (6, 30), (3, 50)]
    code, data = run_json("knapsack", *(f"{w}:{v}" for w, v in items), "--capacity", 10)
    assert code == 0 and is_valid_knapsack(items, 10, data["answer"])
    assert data["objective"] == sum(items[i][1] for i in data["answer"]) == 90

    subsets = [[0, 1, 2], [2, 3], [3, 4], [0, 4], [1, 3]]
    args = [a for s in subsets for a in ("--subset", ",".join(map(str, s)))]
    code, data = run_json("set-cover", "--universe", 5, *args)
    assert code == 0 and is_set_cover(5, subsets, data["answer"]) and data["objective"] == 2


# --- Bad input, through a real process: one error line, exit 2, no traceback ----------------

BAD_INPUTS = {
    "malformed DIMACS": ("sat", "{junk.cnf}"),
    "missing CNF file": ("sat", "{missing.cnf}"),
    "malformed TSPLIB": ("tsp", "--file", "{junk.tsp}"),
    "missing TSPLIB file": ("tsp", "--file", "{missing.tsp}"),
    "4-literal clause given to the 3-SAT reduction": ("reductions", "sat3-is", "{four.cnf}"),
    "edge outside the graph": ("clique", "--n", "3", "--edges", "0-5"),
    "self loop": ("hamiltonian", "--n", "2", "--edges", "0-0"),
    "negative vertex count": ("coloring", "--n", "-1"),
    "negative number in subset sum": ("subset-sum", "-3", "5", "--target", "2"),
    "negative capacity": ("knapsack", "1:1", "--capacity", "-1"),
    "element outside the universe": ("set-cover", "--universe", "2", "--subset", "0,5"),
    "exact TSP solver past its limit": ("tsp", "--n", "16", "--solver", "held-karp"),
    "no cities": ("tsp", "--n", "0"),
}


@pytest.mark.parametrize("json_flag", [False, True], ids=["text", "json"])
@pytest.mark.parametrize("name", BAD_INPUTS)
def test_bad_input_is_one_error_line_and_exit_2(tmp_path, name, json_flag):
    (tmp_path / "junk.cnf").write_text("p cnf 2 1\n1 x 0\n")
    (tmp_path / "four.cnf").write_text("p cnf 4 1\n1 2 3 4 0\n")
    (tmp_path / "junk.tsp").write_text(
        "NAME: junk\nTYPE: TSP\nDIMENSION: 3\nEDGE_WEIGHT_TYPE: EUC_2D\nNODE_COORD_SECTION\n1 0 0\n2 0 x\nEOF\n"
    )
    args = [str(tmp_path / a[1:-1]) if a.startswith("{") else a for a in BAD_INPUTS[name]]
    r = run_cli(*(["--json"] if json_flag else []), *args)
    assert r.returncode == 2
    assert "Traceback" not in r.stderr
    assert r.stderr.startswith("error: ") and len(r.stderr.splitlines()) == 1, r.stderr
    assert r.stdout == "", "a failed run prints no result, so a pipeline cannot mistake it for one"


# --- Benchmark and verifier scripts -----------------------------------------------------------

def run_script(name, *args):
    return subprocess.run([sys.executable, str(BENCHMARKS / name), *args], capture_output=True,
                          text=True, timeout=300, cwd=str(ROOT), check=False)


def test_verify_script_passes_and_prints_its_table():
    r = run_script("verify.py", "--instances", "10")
    assert r.returncode == 0, r.stdout + r.stderr
    for problem in ("SAT", "TSP", "Subset sum", "Knapsack", "Graphs", "Set cover", "Reduction 3SAT->IS"):
        assert problem in r.stdout
    assert r.stdout.rstrip().endswith("All checks passed.")


@pytest.mark.parametrize("count", ["0", "-5", "1"])
def test_verify_script_runs_every_check_for_any_valid_count(count):
    r = run_script("verify.py", "--instances", count)
    if count == "1":
        assert r.returncode == 0, r.stdout + r.stderr
        assert re.search(r"^Reduction 3SAT->IS\s+1\s", r.stdout, re.M), "every section runs at least once"
    else:
        assert r.returncode == 2, "a count below 1 is a usage error, not a crash"
        assert "Traceback" not in r.stderr and "--instances" in r.stderr


def run_in_process(script, argv, monkeypatch):
    """Run a benchmark script as __main__ in this process, so a solver can be swapped out."""
    monkeypatch.setattr(sys, "argv", [str(script), *argv])
    monkeypatch.syspath_prepend(str(ROOT))
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(str(script), run_name="__main__")
    return exc.value.code


def test_verify_script_fails_when_a_solver_is_wrong(monkeypatch, capsys):
    """The backtest is only worth running in CI if it catches a broken solver."""
    monkeypatch.setattr(nplab, "dpll", lambda clauses: None)  # claims everything is UNSAT
    code = run_in_process(BENCHMARKS / "verify.py", ["--instances", "6"], monkeypatch)
    out = capsys.readouterr().out
    assert code == 1
    assert "FAILED" in out and "sat agree" in out


def test_families_benchmark_passes():
    r = run_script("families_benchmark.py", "--quick")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "pigeonhole(3)" in r.stdout and "all structured-family checks passed" in r.stdout


def test_families_benchmark_fails_when_solvers_disagree(monkeypatch, capsys):
    cdcl_module = importlib.import_module("nplab.cdcl")
    monkeypatch.setattr(cdcl_module, "cdcl", lambda clauses: None)  # never finds a model
    code = run_in_process(BENCHMARKS / "families_benchmark.py", ["--quick"], monkeypatch)
    assert "solvers disagree on planted" in str(code)


class FakeSelector:
    """Stands in for the learned SAT selector so the script's checks run in milliseconds."""

    def __init__(self, wrong=False):
        self.wrong = wrong

    def __call__(self):
        return self

    def fit(self, **kwargs):
        return self

    def solve(self, clauses, seed=0):
        answer = None if self.wrong else dpll(clauses)
        return answer, "fake", 0


class FakeTSP:
    def fit(self, **kwargs):
        return self

    def solve(self, d, polish=True):
        return tsp_two_opt(d)


@pytest.mark.parametrize("wrong", [False, True], ids=["correct", "wrong-selector"])
def test_ai_benchmark_exit_code_reflects_its_correctness_checks(monkeypatch, capsys, wrong):
    import nplab.ml as ml

    monkeypatch.setattr(ml, "SolverSelector", FakeSelector(wrong))
    monkeypatch.setattr(ml, "LearnedTSP", FakeTSP)
    monkeypatch.setattr(ml, "evaluate_selector", lambda sel, count: {
        "dpll": 1, "walksat": 1, "selector": 1, "oracle": 1, "accuracy": 1.0})
    monkeypatch.setattr(ml, "evaluate_tsp", lambda *a, **k: {})
    code = run_in_process(BENCHMARKS / "ai_benchmark.py", ["--quick"], monkeypatch)
    out = capsys.readouterr().out
    if wrong:
        assert code == 1, "wrong SAT answers from the selector must fail the run"
        assert "Correctness check: 0 wrong answers" not in out
    else:
        assert code == 0
        assert "Correctness check: 0 wrong answers out of 40 formulas." in out
        assert "Correctness check: 0 invalid tours out of 20." in out


def test_bench_quick_with_a_documented_plugin_prints_the_table_and_writes_nothing(tmp_path):
    """docs/plugins.md: register a solver, run `bench.py --plugins`, find it in the table."""
    doc = ROOT / "docs" / "benchmarks.md"
    before = doc.read_bytes()
    plugin_block = (ROOT / "docs" / "plugins.md").read_text(encoding="utf-8").split("```python\n")[1]
    plugin_block = plugin_block.split("```")[0]
    driver = tmp_path / "driver.py"
    driver.write_text(
        "import runpy, sys\n"
        f"exec({plugin_block!r})\n"
        f"sys.argv = [{str(BENCHMARKS / 'bench.py')!r}, '--quick', '--no-adapters', '--plugins']\n"
        f"runpy.run_path({str(BENCHMARKS / 'bench.py')!r}, run_name='__main__')\n"
    )
    r = subprocess.run([sys.executable, str(driver)], capture_output=True, text=True, timeout=300,
                       cwd=str(tmp_path), env={**os.environ, "PYTHONPATH": str(ROOT)}, check=False)
    assert r.returncode == 0, r.stderr
    out = r.stdout
    assert out.startswith("# Benchmarks")
    rows = [line for line in out.splitlines() if line.startswith("| ") and "---" not in line][1:]
    assert any("np-lab:held-karp" in row and "solver verdict" in row for row in rows)
    assert any("np-lab:2-opt" in row and row.rstrip().endswith("| none |") for row in rows)
    assert any("my-sat" in row for row in rows), "the registered plugin joins the table"
    assert "PySAT skipped" in out
    assert doc.read_bytes() == before, "--quick prints the table; it must not rewrite docs/benchmarks.md"


# --- docs/interop.md: the shown files and outputs are what the code produces -----------------

def test_interop_document_examples_produce_the_shown_files_and_results(tmp_path, monkeypatch):
    text = (ROOT / "docs" / "interop.md").read_text(encoding="utf-8")
    blocks = text.split("```")
    code_blocks = [b[len("python\n"):] for b in blocks[1::2] if b.startswith("python\n")]
    shown = [b.lstrip("\n") for b in blocks[1::2] if not b.startswith(("python\n", "sh\n", "toml\n"))]
    monkeypatch.chdir(tmp_path)

    # DIMACS round trip.
    ns: dict = {}
    exec(code_blocks[0], ns)
    written = (tmp_path / "example.cnf").read_text()
    assert shown[0].startswith(written)
    assert "same clauses back: True" in shown[0] and ns["restored"] == ns["clauses"]
    assert f"DPLL: {ns['dpll'](ns['restored'])}" in shown[0]

    # TSPLIB round trip with an explicit matrix.
    exec(code_blocks[1], ns)
    written = (tmp_path / "four.tsp").read_text()
    assert shown[1].startswith(written)
    assert ns["restored"].distance_matrix() == ns["matrix"]
    assert f"optimal tour: {ns['tsp_held_karp'](ns['restored'].distance_matrix())}" in shown[1]

    # Coordinates read from a string.
    exec(code_blocks[2], ns)
    points = ns["points"]
    assert f"coordinates: {points.coords}" in shown[2]
    assert f"distances: {points.distance_matrix()}" in shown[2]
    assert f"optimal tour: {ns['tsp_held_karp'](points.distance_matrix())}" in shown[2]
