"""Build the new repository with exactly one commit (Spec 033, research R1–R3, R10).

The commit is written with one ``git fast-import`` stream: no parent, author
and committer given explicitly, time in UTC, every file with its mode. No hooks
run and no configuration of the user is involved. Afterwards paths, modes and
blob hashes are compared with the source commit; equal blob hashes prove
byte-equal files (SC-002).
"""

from __future__ import annotations

import os
import shutil
import stat
import sys
from collections.abc import Callable, Sequence
from datetime import datetime, timezone
from pathlib import Path

from tools.publish.errors import UsageError
from tools.publish.settings import Identity
from tools.publish.source import SourceFile, run_git

BRANCH = "refs/heads/master"


def check_target(target: Path, project: Path) -> None:
    """The target lies outside the project and does not exist or is an empty folder (FR-017)."""
    resolved = target.resolve()
    project = project.resolve()
    if resolved == project or project in resolved.parents:
        raise UsageError(f"Der Zielordner {target} liegt im Projektordner; er muss außerhalb liegen.")
    if resolved.exists():
        if not resolved.is_dir():
            raise UsageError(f"Der Zielordner {target} ist eine Datei.")
        if any(resolved.iterdir()):
            raise UsageError(f"Der Zielordner {target} ist nicht leer.")


def prepare_target(target: Path) -> bool:
    """Create the target folder if needed; return whether it was created here."""
    if target.exists():
        return False
    target.mkdir(parents=True)
    return True


def _make_writable_and_retry(function: Callable[..., object], path: str, *_: object) -> None:
    """Git object files are read-only; under Windows rmtree cannot delete them otherwise."""
    os.chmod(path, stat.S_IWRITE | stat.S_IREAD | stat.S_IEXEC)
    parent = os.path.dirname(path)
    if parent:
        os.chmod(parent, stat.S_IWRITE | stat.S_IREAD | stat.S_IEXEC)
    function(path)


def _remove(path: Path) -> None:
    if path.is_dir() and not path.is_symlink():
        for folder, _, _ in os.walk(path):
            os.chmod(folder, stat.S_IWRITE | stat.S_IREAD | stat.S_IEXEC)
        if sys.version_info >= (3, 12):
            shutil.rmtree(path, onexc=_make_writable_and_retry)
        else:
            shutil.rmtree(path, onerror=_make_writable_and_retry)
    else:
        path.unlink()


def cleanup_target(target: Path, created: bool) -> None:
    """Remove a created target folder, empty a folder that was empty before (FR-018)."""
    if not target.exists():
        return
    if created:
        _remove(target)
    else:
        for child in target.iterdir():
            _remove(child)


def _quote_path(path: str) -> bytes:
    raw = path.encode("utf-8", "surrogateescape")
    if b"\n" in raw or raw.startswith(b'"'):
        escaped = raw.replace(b"\\", b"\\\\").replace(b'"', b'\\"').replace(b"\n", b"\\n")
        return b'"' + escaped + b'"'
    return raw


def fast_import_stream(files: Sequence[SourceFile], identity: Identity, message: str, now: datetime) -> bytes:
    """One commit without a parent on master, time in UTC (research R1, R3)."""
    seconds = int(now.timestamp())
    person = f"{identity.name} <{identity.email}> {seconds} +0000".encode()
    text = message.encode("utf-8")
    parts = [b"commit " + BRANCH.encode() + b"\n",
             b"author " + person + b"\n",
             b"committer " + person + b"\n",
             b"data %d\n" % len(text), text, b"\n"]
    for file in files:
        parts += [b"M " + file.mode.encode() + b" inline " + _quote_path(file.path) + b"\n",
                  b"data %d\n" % len(file.data), file.data, b"\n"]
    return b"".join(parts)


def verify(target: Path, files: Sequence[SourceFile]) -> None:
    """Exactly one commit, and the same paths, modes and blobs as expected (SC-002)."""
    count = run_git(target, "rev-list", "--count", "--all").decode().strip()
    if count != "1":
        raise UsageError(f"Gegenprüfung fehlgeschlagen: {count} Commits statt 1.")
    listing = run_git(target, "ls-tree", "-r", "-z", "--full-tree", "HEAD")
    actual = set()
    for raw in listing.split(b"\0"):
        if raw:
            meta, path = raw.split(b"\t", 1)
            mode, _, blob = meta.decode("ascii").split()
            actual.add((path.decode("utf-8", "surrogateescape"), mode, blob))
    expected = {(file.path, file.mode, file.blob) for file in files}
    if actual != expected:
        missing = sorted(p for p, _, _ in expected - actual)
        extra = sorted(p for p, _, _ in actual - expected)
        raise UsageError(f"Gegenprüfung fehlgeschlagen: abweichend {missing[:5]} / zusätzlich {extra[:5]}.")


def build_repo(target: Path, files: Sequence[SourceFile], identity: Identity, message: str,
               now: datetime) -> str:
    """Create the repository in the (existing, empty) target; return the commit hash."""
    run_git(target, "init", "--quiet", "--template=")
    for key, value in (("user.name", identity.name), ("user.email", identity.email), ("core.autocrlf", "false")):
        run_git(target, "config", "--local", key, value)
    run_git(target, "fast-import", "--quiet", input=fast_import_stream(files, identity, message, now))
    run_git(target, "symbolic-ref", "HEAD", BRANCH)
    run_git(target, "reset", "--hard", "--quiet")
    verify(target, files)
    return run_git(target, "rev-parse", "HEAD").decode().strip()


def build_into(target: Path, files: Sequence[SourceFile], identity: Identity, message: str,
               now: datetime | None = None) -> str:
    """Prepare the target, build, and clean up on any failure or Ctrl+C (FR-018)."""
    now = now or datetime.now(timezone.utc)
    created = prepare_target(target)
    try:
        return build_repo(target, files, identity, message, now)
    except BaseException:
        cleanup_target(target, created)
        raise
