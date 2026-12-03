import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = sorted((ROOT / "examples").glob("*.py"))


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: p.name)
def test_example_runs(script):
    r = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, timeout=120,
                       env={"PYTHONPATH": str(ROOT), "PATH": ""})
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip()


def test_notebook_code_cells_run():
    nb = json.loads((ROOT / "examples" / "tour.ipynb").read_text())
    ns: dict = {}
    for cell in nb["cells"]:
        if cell["cell_type"] == "code":
            exec("".join(cell["source"]), ns)


def test_version_consistent():
    import re

    import nplab

    text = (ROOT / "pyproject.toml").read_text()
    m = re.search(r"^version = ['\"]([^'\"]+)['\"]", text, re.M)
    assert m and m.group(1) == nplab.__version__
    assert nplab.__version__ in (ROOT / "CHANGELOG.md").read_text().split("\n## ")[1]


def test_public_api_exports_resolve():
    import nplab

    for name in nplab.__all__:
        assert hasattr(nplab, name), name
