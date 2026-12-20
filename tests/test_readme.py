"""The README's Python examples are executable: run them so their outputs stay true."""
import doctest
import re
from pathlib import Path

import pytest

README = Path(__file__).resolve().parent.parent / "README.md"
FENCE = re.compile(r"^```python\n(.*?)^```", re.DOTALL | re.MULTILINE)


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
