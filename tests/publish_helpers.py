"""Helpers for the tests of the publishing tool (Spec 033, research R11).

Every test works on small Git repositories in ``tmp_path`` with its own global
Git configuration, so the configuration of the developer plays no part. Values
that the privacy scan would report (addresses, keys, home paths) are built at
run time, so the checked-in test files themselves stay free of findings.
"""

from __future__ import annotations

import lzma
import os
import subprocess
from pathlib import Path

import pytest

# Invented values only (SC-006); the address uses GitHub's no-reply form.
TEST_NAME = "Test Publisher"
TEST_EMAIL = "12345+test-publisher" + "@users.noreply.github.com"
TEST_AUTHOR = f"{TEST_NAME} <{TEST_EMAIL}>"
TEST_TERM = "Erika Mustermann"
FAKE_USER = "maxuser"

FileSpec = bytes | tuple[str, bytes]


def git(repo: Path, *args: str, input: bytes | None = None) -> str:
    """Run git in ``repo`` and return stdout as text."""
    result = subprocess.run(["git", *args], cwd=repo, input=input, capture_output=True, check=True)
    return result.stdout.decode("utf-8", "surrogateescape")


@pytest.fixture
def git_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Own global Git configuration with a fixed test identity; no system configuration."""
    config = tmp_path / "gitconfig-global"
    config.write_text(
        f"[user]\n\tname = Global Person\n\temail = global{'@'}example.org\n"
        "[init]\n\tdefaultBranch = main\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "CMD_PS_PUBLISH_CONFIG"):
        monkeypatch.delenv(name, raising=False)
    return config


@pytest.fixture
def publish_settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Test settings file with identity and one invented search term (FR-016a)."""
    path = tmp_path / "publish.toml"
    write_settings(path)
    monkeypatch.setenv("CMD_PS_PUBLISH_CONFIG", str(path))
    return path


def write_settings(path: Path, *, identity: bool = True, terms: tuple[str, ...] = (TEST_TERM,),
                   extra: str = "") -> Path:
    lines = []
    if identity:
        lines += ["[identity]", f'name = "{TEST_NAME}"', f'email = "{TEST_EMAIL}"', ""]
    lines += ["[search]", "terms = [" + ", ".join(f'"{term}"' for term in terms) + "]", ""]
    path.write_text("\n".join(lines) + extra, encoding="utf-8")
    return path


def make_repo(base: Path, files: dict[str, FileSpec], branch: str = "master",
              ignored: tuple[str, ...] = (), symlinks: dict[str, str] | None = None) -> Path:
    """Create a repository with one commit; a tuple value gives the mode, e.g. ``("100755", b"...")``."""
    repo = base / "project"
    repo.mkdir(parents=True)
    git(repo, "init", "--quiet", f"--initial-branch={branch}")
    if ignored:
        files = {**files, ".gitignore": "\n".join(ignored).encode() + b"\n"}
    for name, spec in files.items():
        mode, data = spec if isinstance(spec, tuple) else ("100644", spec)
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        if mode == "100755":
            path.chmod(0o755)
    for name, target in (symlinks or {}).items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        os.symlink(target, path)
    git(repo, "add", "--all")
    for name, spec in files.items():
        if isinstance(spec, tuple) and spec[0] == "100755":
            git(repo, "update-index", "--chmod=+x", name)
    git(repo, "commit", "--quiet", "-m", "start")
    return repo


def xz_bytes(data: bytes) -> bytes:
    return lzma.compress(data, format=lzma.FORMAT_XZ)


def snapshot_repo(repo: Path) -> tuple[object, ...]:
    """State that must not change through the tool (SC-005)."""
    git_dir = repo / ".git"
    index = git_dir / "index"
    return (
        git(repo, "rev-parse", "HEAD"),
        git(repo, "for-each-ref", "--format=%(refname) %(objectname)"),
        git(repo, "stash", "list"),
        git(repo, "--no-optional-locks", "status", "--porcelain=v1", "--untracked-files=all", "--ignored"),
        (git_dir / "config").read_bytes(),
        index.stat().st_mtime_ns if index.exists() else None,
        sorted(p.name for p in git_dir.iterdir()),
    )


# --- Values the scan reports, assembled at run time --------------------------

def home_path(user: str = FAKE_USER) -> str:
    return "/" + "home" + "/" + user + "/projekt"


def private_address() -> str:
    return "jemand" + "@" + "beispiel" + ".de"


def pem_header() -> str:
    return "-----" + "BEGIN OPENSSH " + "PRIVATE KEY" + "-----"


def github_token() -> str:
    return "gh" + "p_" + "A1b2C3d4" * 5
