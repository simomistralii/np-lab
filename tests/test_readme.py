"""The README's examples are executable: run them so their outputs stay true."""
import doctest
import re
import subprocess
import sys
from pathlib import Path

import pytest

README = Path(__file__).resolve().parent.parent / "README.md"
FENCE = re.compile(r"^```python\n(.*?)^```", re.DOTALL | re.MULTILINE)
CONSOLE = re.compile(r"^```console\n(.*?)^```", re.DOTALL | re.MULTILINE)


def doctest_blocks():
    text = README.read_text(encoding="utf-8")
    return [block for block in FENCE.findall(text) if block.lstrip().startswith(">>>")]


def test_readme_has_doctest_examples():
    assert len(doctest_blocks()) >= 2


@pytest.mark.parametrize("index", range(len(doctest_blocks())))
def test_readme_example_runs_and_matches(index):
    block = doctest_blocks()[index]
    parser = doctest.DocTestParser()
    test = parser.get_doctest(block, {}, f"README.md block {index}", str(README), 0)
    runner = doctest.DocTestRunner(optionflags=doctest.NORMALIZE_WHITESPACE)
    runner.run(test)
    result = runner.summarize(verbose=False)
    assert result.attempted > 0
    assert result.failed == 0, f"README.md example block {index} no longer matches its shown output"


def test_readme_hero_image_exists():
    text = README.read_text(encoding="utf-8")
    assert "docs/assets/hero.svg" in text
    assert (README.parent / "docs" / "assets" / "hero.svg").is_file()


def test_readme_console_tour_example_runs():
    """The quick start's tour example is a console block, so doctest never sees it.

    It needs no third-party tool, so it can be run here: the command is executed and
    every printed line has to match the block character for character.
    """
    blocks = [b for b in CONSOLE.findall(README.read_text(encoding="utf-8")) if "nplab tsp --n 10 --seed 3" in b]
    assert blocks, "the quick start's tour example is gone"
    lines = [line.strip() for line in blocks[0].strip().splitlines() if line.strip()]
    assert lines[0].startswith("$ nplab tsp"), lines[0]
    command = lines[0].lstrip("$ ").split()
    expected = lines[1:]
    result = subprocess.run(
        [sys.executable, "-m", "nplab", *command[1:]],
        capture_output=True,
        text=True,
        timeout=120,
        cwd=str(README.parent),
    )
    assert result.returncode == 0, result.stderr
    assert [line.strip() for line in result.stdout.strip().splitlines()] == expected


@pytest.mark.parametrize("marker", [
    "nplab research attack --solver cdcl",
    "nplab research minimize --function majority",
])
def test_readme_research_console_examples_run_and_match(marker):
    """The research bench's console blocks are deterministic, so they are run
    here and every printed line has to match the README character for character."""
    blocks = [b for b in CONSOLE.findall(README.read_text(encoding="utf-8")) if marker in b]
    assert blocks, f"the README example for {marker!r} is gone"
    lines = blocks[0].strip().splitlines()
    assert lines[0].startswith("$ nplab research")
    command = lines[0].lstrip("$ ").split()[1:]
    expected = [line for line in lines[1:]]
    result = subprocess.run(
        [sys.executable, "-m", "nplab", *command],
        capture_output=True,
        text=True,
        timeout=300,
        cwd=str(README.parent),
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.rstrip("\n").splitlines() == expected
