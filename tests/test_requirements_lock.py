"""requirements-lock.txt fixes the versions within the ranges of pyproject.toml."""

from __future__ import annotations

import tomllib
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version

PROJECT_DIR = Path(__file__).resolve().parent.parent


def _pins() -> dict[str, Version]:
    pins: dict[str, Version] = {}
    for line in (PROJECT_DIR / "requirements-lock.txt").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, separator, version = line.partition("==")
        assert separator, f"keine feste Version: {line}"
        pins[canonicalize_name(name)] = Version(version)
    return pins


def _direct_requirements() -> list[Requirement]:
    project = tomllib.loads((PROJECT_DIR / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    texts = list(project["dependencies"])
    for group in project["optional-dependencies"].values():
        texts.extend(group)
    return [Requirement(text) for text in texts]


def test_every_direct_dependency_is_pinned_within_its_range() -> None:
    pins = _pins()
    for requirement in _direct_requirements():
        name = canonicalize_name(requirement.name)
        assert name in pins, f"{requirement.name} fehlt in requirements-lock.txt"
        assert requirement.specifier.contains(pins[name]), (
            f"{requirement.name}=={pins[name]} liegt nicht in {requirement.specifier}")


def test_every_direct_dependency_has_an_upper_bound() -> None:
    # A new major version must not arrive unnoticed.
    for requirement in _direct_requirements():
        assert any(spec.operator in ("<", "<=", "==", "~=") for spec in requirement.specifier), (
            f"{requirement} hat keine Obergrenze")


def test_the_project_itself_is_not_pinned() -> None:
    assert "cmd-partitionscout" not in _pins()
