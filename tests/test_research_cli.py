"""The `nplab research` subcommands, in text and JSON form."""
import json

import pytest

from nplab import loads_dimacs_cnf
from nplab.__main__ import main
from nplab.research import FAMILIES


def out(capsys) -> str:
    return capsys.readouterr().out


def test_families_lists_every_family(capsys):
    assert main(["research", "families"]) == 0
    text = out(capsys)
    for name in FAMILIES:
        assert name in text
    assert main(["research", "families", "--json"]) == 0
    rows = json.loads(out(capsys))["answer"]
    assert {r["family"] for r in rows} == set(FAMILIES)
    assert all(r["sizes"] and r["description"] for r in rows)


def test_reproduce_prints_a_readable_dimacs_instance(capsys):
    assert main(["research", "reproduce", "pigeonhole", "3"]) == 0
    text = out(capsys)
    assert "c known answer: UNSAT" in text
    assert loads_dimacs_cnf(text) == FAMILIES["pigeonhole"].make(3, 0).clauses
    assert main(["research", "reproduce", "random-3sat", "10", "--seed", "4", "--json"]) == 0
    payload = json.loads(out(capsys))["answer"]
    assert payload["expected"] is None
    assert loads_dimacs_cnf(payload["dimacs"])


def test_reproduce_reports_an_unknown_family_as_an_error(capsys):
    assert main(["research", "reproduce", "nope", "3"]) == 2
    assert "error:" in capsys.readouterr().err


def test_attack_runs_a_solver_and_reports_a_verdict(capsys):
    assert main(["research", "attack", "--solver", "dpll", "--family", "pigeonhole",
                 "--seeds", "1", "--max-seconds", "0.3"]) == 0
    text = out(capsys)
    assert "verdict:" in text and "pigeonhole" in text
    assert main(["research", "attack", "--solver", "cdcl", "--family", "ordering",
                 "--seeds", "1", "--max-seconds", "0.3", "--json"]) == 0
    payload = json.loads(out(capsys))["answer"]
    assert payload["failures"] == []
    assert payload["families"][0]["family"] == "ordering"


def test_minimize_reports_the_exact_gate_count(capsys):
    assert main(["research", "minimize", "--function", "majority", "--n", "3"]) == 0
    text = out(capsys)
    assert "4 gates" in text
    assert "counting says" in text
    assert main(["research", "minimize", "--function", "parity", "--n", "3", "--json"]) == 0
    payload = json.loads(out(capsys))
    assert payload["answer"]["size"] == 2
    assert payload["objective"] == 2


def test_minimize_reports_when_the_budget_is_too_small(capsys):
    assert main(["research", "minimize", "--function", "majority", "--n", "3",
                 "--max-size", "2"]) == 1
    assert "every smaller size was refuted" in out(capsys)


@pytest.mark.parametrize("family,size,unsat", [("pigeonhole", 3, True), ("planted-3sat", 10, False)])
def test_refute_builds_or_declines_a_refutation(tmp_path, capsys, family, size, unsat):
    path = tmp_path / "f.cnf"
    assert main(["research", "reproduce", family, str(size)]) == 0
    path.write_text(out(capsys))
    code = main(["research", "refute", str(path)])
    text = out(capsys)
    if unsat:
        assert code == 0 and "tree-like resolution refutation" in text
    else:
        assert code == 1 and "satisfiable" in text


def test_refute_can_search_by_width(tmp_path, capsys):
    path = tmp_path / "php.cnf"
    assert main(["research", "reproduce", "pigeonhole", "3"]) == 0
    path.write_text(out(capsys))
    assert main(["research", "refute", str(path), "--width", "4"]) == 0
    assert "smallest refutation width: 3" in out(capsys)
    assert main(["research", "refute", str(path), "--width", "2"]) == 1
    assert "no refutation with clauses of width <= 2" in out(capsys)


def test_refute_json_reports_the_proof_size(tmp_path, capsys):
    path = tmp_path / "php.cnf"
    assert main(["research", "reproduce", "pigeonhole", "2"]) == 0
    path.write_text(out(capsys))
    assert main(["research", "refute", str(path), "--json"]) == 0
    payload = json.loads(out(capsys))
    assert payload["status"] == "UNSAT"
    assert payload["answer"] > 0 and payload["objective"] > 0


def test_barriers_prints_the_checklist(capsys):
    assert main(["research", "barriers"]) == 0
    text = out(capsys)
    for name in ("relativization", "natural proofs", "algebrization", "common errors"):
        assert name in text
    assert main(["research", "barriers", "--json"]) == 0
    rows = json.loads(out(capsys))["answer"]
    assert len(rows) >= 10
    assert all(r["question"].endswith("?") for r in rows)
