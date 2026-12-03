import subprocess
import sys

from nplab.__main__ import main


def test_cli_sat_sat_and_unsat(tmp_path, capsys):
    ok = tmp_path / "ok.cnf"
    ok.write_text("p cnf 2 2\n1 2 0\n-1 2 0\n")
    assert main(["sat", str(ok)]) == 0
    assert "SAT" in capsys.readouterr().out
    bad = tmp_path / "bad.cnf"
    bad.write_text("p cnf 1 2\n1 0\n-1 0\n")
    assert main(["sat", str(bad)]) == 1
    assert "UNSAT" in capsys.readouterr().out


def test_cli_tsp_and_subset_sum(capsys):
    assert main(["tsp", "--n", "7", "--seed", "1"]) == 0
    out = capsys.readouterr().out
    assert "2-opt" in out and "optimal" in out
    assert main(["subset-sum", "3", "34", "4", "12", "5", "2", "--target", "9"]) == 0
    assert main(["subset-sum", "2", "4", "--target", "5"]) == 1


def test_module_entry_point():
    r = subprocess.run([sys.executable, "-m", "nplab", "subset-sum", "1", "2", "3", "--target", "5"],
                       capture_output=True, text=True, check=False)
    assert r.returncode == 0 and "subset" in r.stdout
