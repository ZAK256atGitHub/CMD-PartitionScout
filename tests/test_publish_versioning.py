"""Version and tag rules (Spec 038, T005)."""

from __future__ import annotations

import sys

import pytest

from tools.publish import versioning

pytestmark = pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib ab Python 3.11")


@pytest.mark.parametrize("text", ["0.1.0", "10.20.30", "1.0.0"])
def test_valid_versions(text) -> None:
    assert versioning.is_valid_version(text)


@pytest.mark.parametrize("text", ["0.1", "0.1.0-beta", "v0.1.0", "", "1.0.0.0", "1.a.0", " 0.1.0"])
def test_invalid_versions(text) -> None:
    assert not versioning.is_valid_version(text)


def test_tag_for_and_tag_check() -> None:
    assert versioning.tag_for("0.1.0") == "v0.1.0"
    assert versioning.is_version_tag("v0.1.0")
    for name in ("0.1.0", "v1.2", "v1.2.3-rc1", "test-tag", "refs/tags/v1.2.3"):
        assert not versioning.is_version_tag(name)


def test_version_from_pyproject() -> None:
    assert versioning.version_from_pyproject('[project]\nname = "x"\nversion = "0.1.0"\n') == "0.1.0"


@pytest.mark.parametrize("text", ['[project]\nname = "x"\n', "[tool.x]\n", "kein = [toml"])
def test_version_from_pyproject_errors(text) -> None:
    with pytest.raises(ValueError):
        versioning.version_from_pyproject(text)
