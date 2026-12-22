"""Version and version tag rules shared by publish and release (Spec 038, research R7, R12, R13).

``pyproject.toml`` is the one source of the version; the tag is ``v`` plus the
version. The workflow filters tags with a glob (``VERSION_TAG_GLOB``), the
pre-push guard and the release command with the regular expression; a test
keeps both in step.
"""

from __future__ import annotations

import re

VERSION_PATTERN = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
VERSION_TAG_PATTERN = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
# GitHub Actions filter pattern for the same tags (release.yml, on.push.tags).
VERSION_TAG_GLOB = "v[0-9]+.[0-9]+.[0-9]+"
TAG_PREFIX = "refs/tags/"


def is_valid_version(text: str) -> bool:
    """True for MAJOR.MINOR.PATCH with digits only (data-model.md Version.text)."""
    return VERSION_PATTERN.match(text) is not None


def is_version_tag(name: str) -> bool:
    """True for a tag name like ``v0.1.0`` (without ``refs/tags/``)."""
    return VERSION_TAG_PATTERN.match(name) is not None


def tag_for(version: str) -> str:
    return f"v{version}"


def version_from_pyproject(text: str) -> str:
    """``[project] version`` of a pyproject.toml given as text; needs tomllib (Python 3.11+)."""
    import tomllib

    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise ValueError(f"pyproject.toml ist kein gültiges TOML: {error}") from error
    version = data.get("project", {}).get("version")
    if not isinstance(version, str):
        raise ValueError("In pyproject.toml fehlt [project] version.")
    return version
