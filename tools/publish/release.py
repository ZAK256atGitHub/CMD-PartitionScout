"""Version tag for a release: ``release_erstellen`` (Spec 038, research R12).

The command tags the sent ``master`` with ``v<version>`` and pushes only that
tag; the release workflow on GitHub starts from it. Before tagging it fetches
``master`` from GitHub, so the tagged commit is public and was checked by
``an_GitHub_senden``. The tagger is the no-reply identity of the settings file,
never the identity of the Git configuration (it would end up in the public tag).
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

from tools.publish import source, versioning
from tools.publish.errors import GitError, UsageError
from tools.publish.settings import Identity, Settings, validate_identity

MASTER = "master"
MASTER_REF = "refs/heads/master"
ORIGIN_MASTER_REF = "refs/remotes/origin/master"


@dataclass(frozen=True)
class ReleasePlan:
    """What the command will tag (data-model.md ReleasePlan)."""

    version: str
    tag: str
    commit: str
    subject: str
    identity: Identity


def _check_origin(repo: Path, repository_url: str) -> None:
    url = source.remote_url(repo)
    if url is None or url.removesuffix(".git").rstrip("/") != repository_url:
        raise UsageError(f"Das Remote „origin“ muss auf {repository_url} zeigen (heute: {url or 'nicht vorhanden'}). "
                         "release_erstellen läuft nur im Klon des öffentlichen Repos.")


def fetch_master(repo: Path) -> None:
    """Refresh ``origin/master`` from GitHub; the guard relies on it, too (research R13)."""
    try:
        source.run_git(repo, "fetch", "--quiet", "--no-tags", "origin", f"+{MASTER_REF}:{ORIGIN_MASTER_REF}")
    except GitError as error:
        raise UsageError(f"Stand von GitHub nicht abrufbar (kein Netz oder keine Anmeldung?): {error}") from error


def remote_tag_exists(repo: Path, tag: str) -> bool:
    try:
        output = source.run_git(repo, "ls-remote", "--tags", "origin", versioning.TAG_PREFIX + tag)
    except GitError as error:
        raise UsageError(f"Tags auf GitHub nicht abrufbar: {error}") from error
    return bool(output.strip())


def check_release_preconditions(repo: Path, settings: Settings, repository_url: str) -> ReleasePlan:
    """Order of contracts/release-command.md, step 3; each failure is a usage error and creates nothing."""
    _check_origin(repo, repository_url)
    fetch_master(repo)
    master = source.rev_parse(repo, MASTER_REF)
    if master is None:
        raise UsageError("Der Branch „master“ fehlt.")
    if master != source.rev_parse(repo, ORIGIN_MASTER_REF):
        raise UsageError("master ist nicht gesendet oder GitHub ist weiter (lokaler master ≠ master auf GitHub). "
                         "Erst mit an_GitHub_senden senden bzw. den Stand holen.")
    try:
        pyproject = source.run_git(repo, "show", f"{MASTER_REF}:pyproject.toml").decode("utf-8")
        version = versioning.version_from_pyproject(pyproject)
    except (GitError, ValueError) as error:
        raise UsageError(f"Version aus pyproject.toml von master nicht lesbar: {error}") from error
    if not versioning.is_valid_version(version):
        raise UsageError(f"Version „{version}“ in pyproject.toml hat nicht die Form MAJOR.MINOR.PATCH.")
    tag = versioning.tag_for(version)
    if source.rev_parse(repo, versioning.TAG_PREFIX + tag) is not None or remote_tag_exists(repo, tag):
        raise UsageError(f"Tag {tag} gibt es schon. Für ein neues Release die Version in pyproject.toml erhöhen "
                         "und neu senden.")
    if settings.identity is None:
        raise UsageError("Keine Git-Identität für den Tag: [identity] in der Einstellungsdatei eintragen "
                         "(No-Reply-Adresse von GitHub).")
    validate_identity(settings.identity)
    subject = source.run_git(repo, "log", "-1", "--format=%s", MASTER_REF).decode("utf-8", "replace").strip()
    return ReleasePlan(version, tag, master, subject, settings.identity)


def tag_message(plan: ReleasePlan) -> str:
    return f"CMD PartitionScout {plan.version}"


def create_tag(repo: Path, plan: ReleasePlan) -> None:
    """Annotated tag on the master commit; tagger from the settings file (research R12)."""
    env = {**os.environ, "GIT_COMMITTER_NAME": plan.identity.name, "GIT_COMMITTER_EMAIL": plan.identity.email}
    source.run_git(repo, "tag", "--annotate", "--message", tag_message(plan), plan.tag, plan.commit, env=env)


def push_tag(repo: Path, tag: str) -> bool:
    """Send this one tag, never forced; git may ask for credentials on the terminal."""
    ref = versioning.TAG_PREFIX + tag
    result = subprocess.run(["git", "push", "--no-follow-tags", "origin", f"{ref}:{ref}"], cwd=repo, check=False)
    return result.returncode == 0


def delete_tag(repo: Path, tag: str) -> None:
    source.run_git(repo, "tag", "--delete", tag, check=False)
