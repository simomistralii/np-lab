import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = sorted((ROOT / "examples").glob("*.py"))
NOTEBOOKS = sorted((ROOT / "examples").glob("*.ipynb"))


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: p.name)
def test_example_runs(script):
    r = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, timeout=120,
                       env={"PYTHONPATH": str(ROOT), "PATH": ""})
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip()


@pytest.mark.parametrize("notebook", NOTEBOOKS, ids=lambda p: p.name)
def test_notebook_code_cells_run(notebook):
    nb = json.loads(notebook.read_text())
    ns: dict = {}
    for cell in nb["cells"]:
        if cell["cell_type"] == "code":
            exec("".join(cell["source"]), ns)


def test_tutorial_notebook_has_saved_outputs():
    """examples/tutorial.ipynb ships executed: a reader opens it and sees it work."""
    nb = json.loads((ROOT / "examples" / "tutorial.ipynb").read_text())
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        assert cell["outputs"], "every code cell in tutorial.ipynb keeps its output"
        assert all(out["output_type"] != "error" for out in cell["outputs"])


def test_tutorial_document_code_blocks_run():
    """The code in docs/tutorial.md is runnable, so the page cannot rot away from the package."""
    text = (ROOT / "docs" / "tutorial.md").read_text()
    blocks = re.findall(r"```python\n(.*?)```", text, re.S)
    assert len(blocks) >= 5
    ns: dict = {}
    for block in blocks:
        exec(block, ns)


def test_api_reference_covers_all_exports_once():
    import nplab

    text = (ROOT / "docs" / "api.md").read_text(encoding="utf-8")
    top_level, _, research = text.partition("## `research`")
    names = re.findall(r"^\| `([A-Za-z_]\w*)` \|", top_level, re.M)
    assert sorted(names) == sorted(nplab.__all__)
    assert research, "the research bench has no section in the API reference"


def test_api_reference_research_section_names_are_exported():
    import nplab.research

    text = (ROOT / "docs" / "api.md").read_text(encoding="utf-8")
    research = text.partition("## `research`")[2]
    names = re.findall(r"^\| `([A-Za-z_]\w*)` \|", research, re.M)
    assert names
    assert set(names) <= set(nplab.research.__all__)


def test_api_reference_code_blocks_run():
    text = (ROOT / "docs" / "api.md").read_text(encoding="utf-8")
    sections = re.split(r"^## `[a-z_]+`$", text, flags=re.M)[1:]
    assert sections
    for section in sections:
        blocks = re.findall(r"```python\n(.*?)```", section, re.S)
        assert len(blocks) == 1
        exec(blocks[0], {})


def test_version_consistent():
    """pyproject, nplab.__version__ and the first CHANGELOG heading must agree.

    This parses the heading instead of looking for the version string somewhere in
    the first section: prose that happens to contain the number is not a release,
    and a check that accepts it proves nothing about what was actually shipped.
    """
    import re

    import nplab

    text = (ROOT / "pyproject.toml").read_text()
    m = re.search(r"^version = ['\"]([^'\"]+)['\"]", text, re.M)
    assert m, "pyproject.toml has no version line"
    headings = re.findall(r"^## (.+)$", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
    assert headings, "CHANGELOG.md has no ## sections"
    first = headings[0].strip()
    assert not first.lower().startswith("unreleased"), (
        "the first CHANGELOG section is 'Unreleased': a released version heading has to come first"
    )
    released = re.match(r"v?(\d+\.\d+\.\d+)\b", first)
    assert released, f"the first CHANGELOG heading {first!r} does not start with a version number"
    assert m.group(1) == nplab.__version__ == released.group(1), (
        "versions disagree: pyproject "
        f"{m.group(1)}, nplab.__version__ {nplab.__version__}, CHANGELOG {released.group(1)}"
    )


def test_public_api_exports_resolve():
    import nplab

    for name in nplab.__all__:
        assert hasattr(nplab, name), name
