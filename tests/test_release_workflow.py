"""The release workflow and its version guard.

A release publishes under a name that PyPI never lets anyone reuse, so the guard
that stops a mismatched tag is worth testing.
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
GUARD = ROOT / ".github" / "check_release_version.py"
WORKFLOW = ROOT / ".github" / "workflows" / "release.yml"


def load_guard():
    spec = importlib.util.spec_from_file_location("check_release_version", GUARD)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_the_guard_accepts_the_current_version():
    import nplab

    guard = load_guard()
    assert guard.packaged_version() == nplab.__version__
    assert guard.module_version() == nplab.__version__
    assert guard.changelog_version() == nplab.__version__
    assert guard.main(["prog", f"v{nplab.__version__}"]) == 0


@pytest.mark.parametrize("tag", ["v0.0.1", "v99.0.0"])
def test_the_guard_rejects_a_tag_that_does_not_match_the_package(tag, capsys):
    guard = load_guard()
    assert guard.main(["prog", tag]) == 1
    assert "the release tag says" in capsys.readouterr().out


def test_the_guard_rejects_a_tag_without_the_v_prefix(capsys):
    import nplab

    guard = load_guard()
    assert guard.main(["prog", nplab.__version__]) == 1
    assert "does not start with 'v'" in capsys.readouterr().out


def test_the_guard_needs_exactly_one_argument():
    guard = load_guard()
    with pytest.raises(SystemExit):
        guard.main(["prog"])
    with pytest.raises(SystemExit):
        guard.main(["prog", "v1.0.0", "extra"])


def test_the_guard_runs_as_a_script():
    import nplab

    done = subprocess.run(
        [sys.executable, str(GUARD), f"v{nplab.__version__}"],
        capture_output=True, text=True, timeout=60, cwd=str(ROOT),
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert nplab.__version__ in done.stdout


def test_the_release_workflow_publishes_only_on_a_release_and_uses_the_token_secret():
    text = WORKFLOW.read_text(encoding="utf-8")
    # the upload authenticates with one repository secret, named in the publish step
    assert text.count("secrets.PYPI_API_TOKEN") == 1
    assert "TWINE_PASSWORD: ${{ secrets.PYPI_API_TOKEN }}" in text
    assert "twine upload --skip-existing dist/*" in text
    assert "python -m twine check dist/*" in text
    # trusted publishing is gone: no OIDC token, no third-party publish action
    assert "id-token: write" not in text
    assert "pypa/gh-action-pypi-publish" not in text
    # both the guard and the publish step are fenced behind the release event
    assert text.count("if: github.event_name == 'release'") == 2
    assert ".github/check_release_version.py" in text
