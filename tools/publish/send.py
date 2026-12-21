"""Send the state of ``develop`` to GitHub as one commit on ``master`` (Spec 034).

The squash commit is built without checking anything out (research R1): the
tree of ``develop`` minus the exclusion list is written through a temporary
index, ``commit-tree`` makes the commit with the no-reply identity and UTC
dates, and ``update-ref`` moves ``master`` only if it still points to the old
commit. Taking it back is the reverse ``update-ref``. Only ``master`` is
pushed, never forced; afterwards ``master`` is merged back into ``develop``.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from tools.publish import source
from tools.publish.errors import UsageError
from tools.publish.settings import Identity, Settings, config_path, parse_identity, validate_identity

MASTER = "master"
DEVELOP = "develop"
MASTER_REF = "refs/heads/master"
DEVELOP_REF = "refs/heads/develop"


@dataclass(frozen=True)
class SendPlan:
    """What will be sent (data-model.md SendPlan)."""

    old_master: str
    develop: str
    tree: str
    added: tuple[str, ...]
    modified: tuple[str, ...]
    deleted: tuple[str, ...]
    skipped: tuple[str, ...]
    message: str
    identity: Identity
    when: datetime

    @property
    def is_empty(self) -> bool:
        return not (self.added or self.modified or self.deleted)


def check_send_preconditions(repo: Path, settings: Settings, author: str | None, message: str,
                             without_terms: bool, repository_url: str) -> Identity:
    """Order of contracts/publish-command.md, steps 2–8 (FR-002); each failure is a usage error."""
    url = source.remote_url(repo)
    if url is None or url.removesuffix(".git").rstrip("/") != repository_url:
        raise UsageError(f"Das Remote „origin“ muss auf {repository_url} zeigen (heute: {url or 'nicht vorhanden'}). "
                         "an_GitHub_senden läuft nur im Klon des öffentlichen Repos.")
    for name, ref in ((MASTER, MASTER_REF), (DEVELOP, DEVELOP_REF)):
        if source.rev_parse(repo, ref) is None:
            raise UsageError(f"Der Branch „{name}“ fehlt. Gearbeitet wird auf „{DEVELOP}“, gesendet wird „{MASTER}“.")
    branch = source.current_branch(repo)
    if branch != DEVELOP:
        raise UsageError(f"Ausgecheckt ist „{branch or 'kein Branch (HEAD losgelöst)'}“; "
                         f"an_GitHub_senden wird auf „{DEVELOP}“ aufgerufen.")
    dirty = source.dirty_paths(repo)
    if dirty:
        raise UsageError("Der Arbeitsbaum ist nicht sauber; erst committen oder aufräumen:\n  " + "\n  ".join(dirty))
    if not source.is_ancestor(repo, MASTER_REF, DEVELOP_REF):
        raise UsageError(f"„{MASTER}“ ist nicht in „{DEVELOP}“ enthalten. Erst übernehmen: git merge master")
    if not message.strip():
        raise UsageError("Die Nachricht für den Commit ist leer.")
    if not settings.terms and not without_terms:
        where = settings.source or config_path(None, {})[0]
        raise UsageError(f"Keine persönlichen Suchbegriffe gefunden (Einstellungsdatei {where}, "
                         "[search] terms = [...]); oder ausdrücklich ohne: --no-search-terms.")
    if author:
        identity = parse_identity(author)
    elif settings.identity:
        identity = settings.identity
    else:
        raise UsageError("Keine Git-Identität angegeben: --author „Name <E-Mail>“ oder [identity] in der "
                         "Einstellungsdatei.")
    validate_identity(identity)
    return identity


def _diff(repo: Path, old_tree: str, new_tree: str) -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
    output = source.run_git(repo, "diff-tree", "-r", "--no-renames", "--name-status", "-z", old_tree, new_tree)
    parts = [part.decode("utf-8", "surrogateescape") for part in output.split(b"\0") if part]
    changes: dict[str, list[str]] = {"A": [], "M": [], "D": []}
    for status, path in zip(parts[::2], parts[1::2], strict=True):
        changes.setdefault(status[:1], []).append(path)
    modified = changes["M"] + changes.get("T", [])
    return tuple(sorted(changes["A"])), tuple(sorted(modified)), tuple(sorted(changes["D"]))


def make_plan(repo: Path, skipped: Sequence[str], message: str, identity: Identity, when: datetime) -> SendPlan:
    """Tree of develop minus ``skipped`` through a temporary index; real index and working tree stay alone."""
    old_master = source.rev_parse(repo, MASTER_REF)
    develop = source.rev_parse(repo, DEVELOP_REF)
    if old_master is None or develop is None:
        raise UsageError("Die Branches „master“ und „develop“ werden gebraucht.")
    with tempfile.TemporaryDirectory(prefix="cmd-ps-send-") as folder:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(folder) / "index")}
        source.run_git(repo, "read-tree", DEVELOP_REF, env=env)
        if skipped:
            paths = b"".join(path.encode("utf-8", "surrogateescape") + b"\0" for path in skipped)
            source.run_git(repo, "update-index", "--force-remove", "-z", "--stdin", input=paths, env=env)
        tree = source.run_git(repo, "write-tree", env=env).decode("ascii").strip()
    added, modified, deleted = _diff(repo, f"{old_master}^{{tree}}", tree)
    return SendPlan(old_master, develop, tree, added, modified, deleted, tuple(sorted(skipped)),
                    message.strip(), identity, when)


def commit_squash(repo: Path, plan: SendPlan) -> str:
    """The one commit on master: parent old master, the message, no-reply identity, dates in UTC (FR-005)."""
    date = f"{int(plan.when.timestamp())} +0000"
    env = {**os.environ,
           "GIT_AUTHOR_NAME": plan.identity.name, "GIT_AUTHOR_EMAIL": plan.identity.email, "GIT_AUTHOR_DATE": date,
           "GIT_COMMITTER_NAME": plan.identity.name, "GIT_COMMITTER_EMAIL": plan.identity.email,
           "GIT_COMMITTER_DATE": date}
    commit = source.run_git(repo, "commit-tree", plan.tree, "-p", plan.old_master, "-F", "-",
                            input=plan.message.encode("utf-8") + b"\n", env=env).decode("ascii").strip()
    # Moves master only if it still points to the old commit.
    source.run_git(repo, "update-ref", "-m", "an_GitHub_senden", MASTER_REF, commit, plan.old_master)
    return commit


def rollback(repo: Path, plan: SendPlan, commit: str) -> None:
    """Put master back on the old commit, but only if it still points to ``commit``."""
    source.run_git(repo, "update-ref", "-m", "an_GitHub_senden: zurückgenommen", MASTER_REF,
                   plan.old_master, commit)


def push(repo: Path) -> bool:
    """Send master only, never forced, no tags (FR-007); git may ask for credentials on the terminal."""
    result = subprocess.run(["git", "push", "--no-follow-tags", "origin", f"{MASTER_REF}:{MASTER_REF}"],
                            cwd=repo, check=False)
    return result.returncode == 0


def merge_back(repo: Path) -> bool:
    """Merge master into the checked-out develop, so master stays contained in develop (FR-009)."""
    result = subprocess.run(["git", "merge", "--quiet", "--no-edit", "--no-ff", MASTER], cwd=repo,
                            capture_output=True, check=False)
    if result.returncode != 0:
        subprocess.run(["git", "merge", "--abort"], cwd=repo, capture_output=True, check=False)
    return result.returncode == 0
