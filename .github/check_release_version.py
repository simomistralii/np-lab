#!/usr/bin/env python3
"""Fail unless the release tag, pyproject.toml, nplab.__version__ and the
first CHANGELOG heading all agree.

A release whose tag does not match the packaged version would publish the wrong
thing under the right name, and PyPI never lets a version be replaced, so this
runs before the build.

Usage: python .github/check_release_version.py v1.2.3
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def packaged_version() -> str:
    """The version in pyproject.toml, read with a regex rather than tomllib so
    this runs on Python 3.10 too, which np-lab still supports."""
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version = "([^"]+)"', text, re.M)
    if match is None:
        raise SystemExit("pyproject.toml has no version line")
    return match.group(1)


def module_version() -> str:
    text = (ROOT / "nplab" / "__init__.py").read_text(encoding="utf-8")
    match = re.search(r'^__version__ = "([^"]+)"', text, re.M)
    if match is None:
        raise SystemExit("nplab/__init__.py has no __version__")
    return match.group(1)


def changelog_version() -> str:
    """The version in the first CHANGELOG heading, which must be a release."""
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    match = re.search(r"^## +v?(\d+\.\d+\.\d+)\b", text, re.M)
    if match is None:
        raise SystemExit("CHANGELOG.md's first heading does not start with a version")
    return match.group(1)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        raise SystemExit("usage: check_release_version.py TAG")
    tag = argv[1]
    if not tag.startswith("v"):
        print(f"error: the release tag {tag!r} does not start with 'v'")
        return 1
    wanted = tag[1:]
    pyproject, module, changelog = packaged_version(), module_version(), changelog_version()
    if not (wanted == pyproject == module == changelog):
        print(
            f"error: the release tag says {wanted}, pyproject.toml says {pyproject}, "
            f"nplab.__version__ says {module} and the CHANGELOG heading says {changelog}"
        )
        return 1
    print(f"the tag, pyproject.toml, nplab.__version__ and the CHANGELOG all say {wanted}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
