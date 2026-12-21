"""Read-only access to the project repository (Spec 033, research R1, R2).

Only reading git commands run in the project. ``status`` runs with
``--no-optional-locks``, so git does not even refresh the stat cache of the
index (FR-005). File contents come from the object database, not from the
working tree: the scan sees exactly what will be committed.
"""

from __future__ import annotations

import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from tools.publish.errors import GitError, UsageError

SUBMODULE_MODE = "160000"


@dataclass(frozen=True)
class SourceFile:
    """A file of the source commit (data-model.md SourceFile)."""

    path: str
    mode: str
    blob: str
    data: bytes


def run_git(repo: Path, *args: str, input: bytes | None = None,
            env: Mapping[str, str] | None = None, check: bool = True) -> bytes:
    """Run git without a shell and return stdout; errors carry git's message."""
    try:
        result = subprocess.run(["git", *args], cwd=repo, input=input, capture_output=True,
                                env=None if env is None else dict(env), check=False)
    except FileNotFoundError as error:
        raise UsageError("Das Programm git wurde nicht gefunden (nicht installiert oder nicht im Suchpfad).") from error
    except NotADirectoryError as error:
        raise UsageError(f"Ordner nicht gefunden: {repo}") from error
    if check and result.returncode != 0:
        message = result.stderr.decode("utf-8", "replace").strip()
        raise GitError(f"git {args[0]} ist fehlgeschlagen: {message}")
    return result.stdout


def _text(data: bytes) -> str:
    return data.decode("utf-8", "surrogateescape").strip()


def project_root(folder: Path) -> Path:
    """Top folder of the repository that contains ``folder``."""
    try:
        return Path(_text(run_git(folder, "rev-parse", "--show-toplevel"))).resolve()
    except GitError as error:
        raise UsageError(f"{folder} ist kein Git-Repo (oder liegt in keinem).") from error


def current_branch(repo: Path) -> str | None:
    """Name of the checked-out branch, ``None`` for a detached HEAD."""
    output = run_git(repo, "symbolic-ref", "--quiet", "--short", "HEAD", check=False)
    return _text(output) or None


def head_commit(repo: Path) -> str:
    return _text(run_git(repo, "rev-parse", "HEAD"))


def dirty_paths(repo: Path) -> list[str]:
    """Changed, staged and untracked (not ignored) paths of the working tree."""
    output = run_git(repo, "--no-optional-locks", "status", "--porcelain=v1", "-z", "--untracked-files=normal")
    entries = output.split(b"\0")
    paths: list[str] = []
    index = 0
    while index < len(entries):
        entry = entries[index]
        index += 1
        if not entry:
            continue
        status, path = entry[:2], entry[3:]
        paths.append(path.decode("utf-8", "surrogateescape"))
        if status[:1] in (b"R", b"C"):
            index += 1  # the original path of a rename or copy follows
    return paths


def rev_parse(repo: Path, ref: str) -> str | None:
    """Commit of ``ref``, ``None`` if it does not exist (Spec 034)."""
    output = run_git(repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}", check=False)
    return _text(output) or None


def is_ancestor(repo: Path, older: str, newer: str) -> bool:
    """True if ``older`` is contained in ``newer``; unknown commits count as not contained."""
    result = subprocess.run(["git", "merge-base", "--is-ancestor", older, newer], cwd=repo,
                            capture_output=True, check=False)
    return result.returncode == 0


def remote_url(repo: Path, name: str = "origin") -> str | None:
    """URL of a remote as configured; unlike ``git remote get-url`` without ``insteadOf`` rewriting."""
    output = run_git(repo, "config", "--get", f"remote.{name}.url", check=False)
    return _text(output) or None


def read_source(repo: Path, rev: str = "HEAD") -> list[SourceFile]:
    """Every file of ``rev`` with mode, blob and content, read with one ``cat-file --batch``."""
    listing = run_git(repo, "ls-tree", "-r", "-z", "--full-tree", rev)
    entries: list[tuple[str, str, str]] = []
    for raw in listing.split(b"\0"):
        if not raw:
            continue
        meta, path = raw.split(b"\t", 1)
        mode, kind, blob = meta.decode("ascii").split()
        name = path.decode("utf-8", "surrogateescape")
        if mode == SUBMODULE_MODE or kind != "blob":
            raise UsageError(f"Der Ausgangscommit enthält ein Submodul ({name}). Sein Inhalt läge nicht im "
                             "neuen Commit; das Werkzeug unterstützt keine Submodule.")
        entries.append((name, mode, blob))
    if not entries:
        return []
    batch = run_git(repo, "cat-file", "--batch", input="".join(f"{blob}\n" for _, _, blob in entries).encode())
    files: list[SourceFile] = []
    position = 0
    for name, mode, blob in entries:
        header_end = batch.index(b"\n", position)
        sha, kind, size = batch[position:header_end].decode("ascii").split()
        if sha != blob or kind != "blob":
            raise GitError(f"git cat-file lieferte {sha} {kind} statt {blob} für {name}.")
        start = header_end + 1
        end = start + int(size)
        files.append(SourceFile(name, mode, blob, batch[start:end]))
        position = end + 1  # newline after the content
    return files
