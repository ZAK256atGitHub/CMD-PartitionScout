"""Pre-push guard for the clone (Spec 034, research R5).

The hook is a short ``sh`` script (Git for Windows runs hooks with its own
``sh``) that hands the push over to ``python -m tools.publish
pre_push_pruefen``. Git runs hooks in the top folder of the working tree, so
the package is found there. If Python or the package is missing, ``exec``
fails and Git refuses the push: the guard fails safe.

Only a fast-forward of ``master`` to ``master`` gets through, and since Spec 038
the creation of a version tag ``vX.Y.Z`` on a commit that already lies on
``master`` of GitHub (``release_erstellen``); other branches and tags, changing
or deleting tags, deletions and forced pushes are refused. The privacy scan of
the pushed commit is done by the command line (``cli.run_pre_push``).
"""

from __future__ import annotations

import os
import stat
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from tools.publish import source, versioning
from tools.publish.errors import UsageError

MARKER = "# cmd-partitionscout publish guard v1"
MASTER_REF = "refs/heads/master"
ORIGIN_MASTER_REF = "refs/remotes/origin/master"


@dataclass(frozen=True)
class PushUpdate:
    """One line git gives the pre-push hook on stdin (data-model.md PushUpdate)."""

    local_ref: str
    local_sha: str
    remote_ref: str
    remote_sha: str


def hook_path(repo: Path) -> Path:
    """Where git looks for the hook; respects ``core.hooksPath``."""
    relative = source.run_git(repo, "rev-parse", "--git-path", "hooks/pre-push").decode("utf-8").strip()
    return repo / relative


def hook_content(python: str) -> str:
    """The hook script; backslashes of Windows paths become slashes, which sh and Windows both accept."""
    path = python.replace("\\", "/")
    for char in ("\\", '"', "$", "`"):
        path = path.replace(char, "\\" + char)
    return ("#!/bin/sh\n"
            f"{MARKER}\n"
            "# Installed by python -m tools.publish (Spec 034): only checked fast-forwards of master\n"
            "# reach GitHub. Never push with --no-verify.\n"
            f'exec "{path}" -m tools.publish pre_push_pruefen "$@"\n')


def install(repo: Path, python: str | None = None) -> bool:
    """Write or refresh the hook; ``True`` if the file changed. A foreign hook is never overwritten."""
    path = hook_path(repo)
    wanted = hook_content(python or sys.executable)
    if path.exists():
        current = path.read_text(encoding="utf-8", errors="replace")
        if MARKER not in current:
            raise UsageError(f"An der Stelle des Pre-Push-Schutzes liegt schon ein anderer Hook: {path}. "
                             "Er wird nicht überschrieben; bitte von Hand prüfen und entfernen.")
        if current == wanted:
            return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(wanted, encoding="utf-8", newline="\n")
    if os.name != "nt":
        path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return True


def parse_updates(text: str) -> list[PushUpdate]:
    updates = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 4:
            updates.append(PushUpdate(*parts))
    return updates


def _is_null(sha: str) -> bool:
    return set(sha) == {"0"}


def is_tag_update(update: PushUpdate) -> bool:
    return update.local_ref.startswith(versioning.TAG_PREFIX) or update.remote_ref.startswith(versioning.TAG_PREFIX)


def tag_name(update: PushUpdate) -> str:
    return update.remote_ref.removeprefix(versioning.TAG_PREFIX)


def _tag_reason(repo: Path, update: PushUpdate) -> str | None:
    """Reason for refusing a tag push, ``None`` for a new version tag on master of GitHub (Spec 038 R13)."""
    name = tag_name(update)
    if update.local_ref != update.remote_ref or not versioning.is_version_tag(name):
        shown = update.remote_ref if update.remote_ref.startswith(versioning.TAG_PREFIX) else update.local_ref
        return f"Push abgelehnt: nur Versions-Tags der Form vX.Y.Z dürfen gesendet werden (hier: {shown})."
    if not _is_null(update.remote_sha):
        return f"Push abgelehnt: Tag {name} gibt es auf GitHub schon; Tags werden nie geändert."
    commit = source.rev_parse(repo, update.local_sha)
    origin = source.rev_parse(repo, ORIGIN_MASTER_REF)
    if commit is None or origin is None or not source.is_ancestor(repo, commit, origin):
        return f"Push abgelehnt: Tag {name} zeigt auf einen Commit, der nicht auf master von GitHub liegt."
    return None


def check_updates(repo: Path, updates: Sequence[PushUpdate]) -> list[str]:
    """Reasons for refusing the push; empty if every update is a fast-forward of master (FR-011)
    or a new version tag on master of GitHub (Spec 038 FR-003)."""
    reasons = []
    for update in updates:
        if _is_null(update.local_sha):
            reasons.append(f"Push abgelehnt: Löschen von {update.remote_ref} auf GitHub ist nicht erlaubt.")
        elif is_tag_update(update):
            reason = _tag_reason(repo, update)
            if reason:
                reasons.append(reason)
        elif update.local_ref != MASTER_REF or update.remote_ref != MASTER_REF:
            shown = update.local_ref if update.local_ref != MASTER_REF else update.remote_ref
            reasons.append(f"Push abgelehnt: nach GitHub darf nur master gesendet werden (hier: {shown}).")
        elif not _is_null(update.remote_sha) and not source.is_ancestor(repo, update.remote_sha, update.local_sha):
            reasons.append("Push abgelehnt: master auf GitHub ist nicht im lokalen master enthalten "
                           "(kein Force-Push). Erst den Stand von GitHub holen und in develop übernehmen.")
    return reasons
