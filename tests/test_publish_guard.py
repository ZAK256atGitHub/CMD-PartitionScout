"""Pre-push guard of an_GitHub_senden (Spec 034, T012–T014)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from publish_helpers import commit_on, git, private_address, remote_refs, write_settings
from tools.publish import guard
from tools.publish.errors import UsageError

ZERO = "0" * 40
MASTER = "refs/heads/master"
pytestmark = pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib ab Python 3.11")


def update(local_ref: str, local_sha: str, remote_ref: str, remote_sha: str) -> guard.PushUpdate:
    return guard.PushUpdate(local_ref, local_sha, remote_ref, remote_sha)


def shas(repo: Path) -> tuple[str, str]:
    """(master, develop) after one more commit on develop."""
    commit_on(repo, {"x.txt": b"x\n"}, "wip")
    return git(repo, "rev-parse", "master").strip(), git(repo, "rev-parse", "develop").strip()


# --- rules without git push (T012) ---------------------------------------------

def test_parse_updates_reads_the_lines_git_gives() -> None:
    text = f"{MASTER} {'a' * 40} {MASTER} {ZERO}\n\n(delete) {ZERO} refs/heads/old {'b' * 40}\n"
    assert guard.parse_updates(text) == [
        update(MASTER, "a" * 40, MASTER, ZERO),
        update("(delete)", ZERO, "refs/heads/old", "b" * 40),
    ]


def test_fast_forward_and_new_master_are_allowed(send_clone) -> None:
    master, develop = shas(send_clone.repo)
    assert guard.check_updates(send_clone.repo, [update(MASTER, develop, MASTER, master)]) == []
    assert guard.check_updates(send_clone.repo, [update(MASTER, develop, MASTER, ZERO)]) == []


@pytest.mark.parametrize("case", ["branch", "tag", "target", "delete", "rewind", "unknown"])
def test_everything_else_is_refused(send_clone, case) -> None:
    master, develop = shas(send_clone.repo)
    line = {
        "branch": update("refs/heads/develop", develop, "refs/heads/develop", ZERO),
        "tag": update("refs/tags/v1", develop, "refs/tags/v1", ZERO),
        "target": update(MASTER, develop, "refs/heads/develop", ZERO),
        "delete": update("(delete)", ZERO, MASTER, master),
        "rewind": update(MASTER, master, MASTER, develop),
        "unknown": update(MASTER, develop, MASTER, "c" * 40),
    }[case]
    reasons = guard.check_updates(send_clone.repo, [line])
    assert len(reasons) == 1 and reasons[0].startswith("Push abgelehnt:"), reasons


# --- installing (T013) ----------------------------------------------------------

def test_install_writes_the_hook_once(send_clone) -> None:
    repo = send_clone.repo
    path = guard.hook_path(repo)
    assert path == repo / ".git" / "hooks" / "pre-push"
    assert guard.install(repo, "/usr/bin/python3") is True
    text = path.read_text(encoding="utf-8")
    assert guard.MARKER in text and '"/usr/bin/python3" -m tools.publish pre_push_pruefen' in text
    if os.name != "nt":
        assert os.access(path, os.X_OK)
    assert guard.install(repo, "/usr/bin/python3") is False   # already current


def test_install_refreshes_its_own_older_hook(send_clone) -> None:
    repo = send_clone.repo
    guard.install(repo, "/old/python")
    assert guard.install(repo, "/new/python") is True
    assert "/new/python" in guard.hook_path(repo).read_text(encoding="utf-8")


def test_install_never_overwrites_a_foreign_hook(send_clone) -> None:
    path = guard.hook_path(send_clone.repo)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/bin/sh\necho mine\n", encoding="utf-8")
    with pytest.raises(UsageError, match="pre-push"):
        guard.install(send_clone.repo)
    assert path.read_text(encoding="utf-8") == "#!/bin/sh\necho mine\n"


def test_hooks_path_setting_is_respected(send_clone, tmp_path) -> None:
    hooks = tmp_path / "myhooks"
    git(send_clone.repo, "config", "core.hooksPath", str(hooks))
    assert guard.hook_path(send_clone.repo) == hooks / "pre-push"
    guard.install(send_clone.repo)
    assert (hooks / "pre-push").exists()


def test_hook_content_uses_forward_slashes_for_windows_paths() -> None:
    text = guard.hook_content("C:\\Program Files\\Python\\python.exe")
    assert 'exec "C:/Program Files/Python/python.exe" -m tools.publish pre_push_pruefen "$@"' in text
    assert text.startswith("#!/bin/sh\n")


# --- real git push through the hook (T014) -------------------------------------

def push(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "push", *args], cwd=repo, capture_output=True, encoding="utf-8", errors="replace", check=False)


@pytest.fixture
def guarded(send_clone):
    guard.install(send_clone.repo, sys.executable)
    return send_clone


@pytest.mark.parametrize(("args", "reason"), [
    (("origin", "develop"), "nur master"),
    (("origin", "--all"), "nur master"),
    (("origin", "--tags"), "nur Versions-Tags"),   # v1 is no version tag (Spec 038)
    (("origin", ":master"), "Löschen"),
])
def test_manual_pushes_other_than_master_are_refused(guarded, args, reason) -> None:
    repo = guarded.repo
    commit_on(repo, {"x.txt": b"x\n"}, "wip")
    git(repo, "tag", "v1")
    before = remote_refs(guarded.bare), git(guarded.bare, "rev-parse", "master")
    result = push(repo, *args)
    assert result.returncode != 0
    assert "Push abgelehnt" in result.stderr and reason in result.stderr, result.stderr
    assert (remote_refs(guarded.bare), git(guarded.bare, "rev-parse", "master")) == before


def test_force_push_of_an_older_master_is_refused(guarded) -> None:
    repo = guarded.repo
    old = git(repo, "rev-parse", "master").strip()
    git(repo, "switch", "--quiet", "master")
    commit_on(repo, {"x.txt": b"x\n"}, "Add x")
    assert push(repo, "origin", "master").returncode == 0
    git(repo, "reset", "--quiet", "--hard", old)          # local master back on the older commit
    result = push(repo, "--force", "origin", "master")
    assert result.returncode != 0 and "Force-Push" in result.stderr, result.stderr
    assert git(guarded.bare, "rev-parse", "master").strip() != old


def test_manual_push_of_master_is_scanned(guarded) -> None:
    repo = guarded.repo
    git(repo, "switch", "--quiet", "master")
    commit_on(repo, {"ok.txt": b"sauber\n"}, "Add ok")
    result = push(repo, "origin", "master")
    assert result.returncode == 0, result.stderr
    commit_on(repo, {"bad.txt": f"Kontakt: {private_address()}\n".encode()}, "Add bad")
    result = push(repo, "origin", "master")
    assert result.returncode != 0 and "Fund" in result.stderr, result.stderr
    assert git(guarded.bare, "rev-parse", "master").strip() != git(repo, "rev-parse", "master").strip()


def test_hook_without_search_terms_lets_a_clean_master_through(guarded, tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("CMD_PS_PUBLISH_CONFIG", str(write_settings(tmp_path / "p.toml", terms=())))
    repo = guarded.repo
    git(repo, "switch", "--quiet", "master")
    commit_on(repo, {"ok.txt": b"sauber\n"}, "Add ok")
    result = push(repo, "origin", "master")
    assert result.returncode == 0, result.stderr
    assert "Suchbegriffe" in result.stderr


def test_hook_that_cannot_run_refuses_the_push(send_clone) -> None:
    repo = send_clone.repo
    guard.install(repo, "/nonexistent/python")
    git(repo, "switch", "--quiet", "master")
    commit_on(repo, {"ok.txt": b"sauber\n"}, "Add ok")
    assert push(repo, "origin", "master").returncode != 0
    assert git(send_clone.bare, "rev-parse", "master").strip() != git(repo, "rev-parse", "master").strip()


# --- version tags (Spec 038, T007; data-model.md PushUpdate) -----------------

TAG_REF = "refs/tags/v0.1.0"


def sent_and_unsent(repo: Path) -> tuple[str, str]:
    """(commit on origin/master, commit only on develop)."""
    _, develop = shas(repo)
    return git(repo, "rev-parse", "refs/remotes/origin/master").strip(), develop


def test_new_version_tag_on_master_of_github_is_allowed(send_clone) -> None:
    sent, _ = sent_and_unsent(send_clone.repo)
    assert guard.check_updates(send_clone.repo, [update(TAG_REF, sent, TAG_REF, ZERO)]) == []


def test_annotated_tag_is_traced_back_to_its_commit(send_clone) -> None:
    repo = send_clone.repo
    sent, _ = sent_and_unsent(repo)
    git(repo, "tag", "-a", "-m", "release", "v0.1.0", sent)
    tag_object = git(repo, "rev-parse", "v0.1.0").strip()
    assert tag_object != sent
    assert guard.check_updates(repo, [update(TAG_REF, tag_object, TAG_REF, ZERO)]) == []


@pytest.mark.parametrize(("case", "reason"), [
    ("name", "nur Versions-Tags"),
    ("short", "nur Versions-Tags"),
    ("suffix", "nur Versions-Tags"),
    ("other-target", "nur Versions-Tags"),
    ("change", "nie geändert"),
    ("delete", "Löschen"),
    ("unsent", "nicht auf master von GitHub"),
])
def test_other_tag_pushes_are_refused(send_clone, case, reason) -> None:
    sent, unsent = sent_and_unsent(send_clone.repo)
    line = {
        "name": update("refs/tags/test-tag", sent, "refs/tags/test-tag", ZERO),
        "short": update("refs/tags/v1.2", sent, "refs/tags/v1.2", ZERO),
        "suffix": update("refs/tags/v1.2.3-rc1", sent, "refs/tags/v1.2.3-rc1", ZERO),
        "other-target": update(TAG_REF, sent, "refs/tags/v0.2.0", ZERO),
        "change": update(TAG_REF, sent, TAG_REF, unsent),
        "delete": update("(delete)", ZERO, TAG_REF, sent),
        "unsent": update(TAG_REF, unsent, TAG_REF, ZERO),
    }[case]
    reasons = guard.check_updates(send_clone.repo, [line])
    assert len(reasons) == 1 and reason in reasons[0], reasons


def test_manual_push_of_a_version_tag_on_master_gets_through(guarded) -> None:
    repo = guarded.repo
    git(repo, "tag", "-a", "-m", "release", "v0.1.0", "master")
    result = push(repo, "origin", "v0.1.0")
    assert result.returncode == 0, result.stderr
    assert "Tag v0.1.0" in result.stderr and "0 Funde" in result.stderr
    assert "refs/tags/v0.1.0" in remote_refs(guarded.bare)


@pytest.mark.parametrize("case", ["name", "unsent", "delete", "force"])
def test_manual_tag_pushes_are_refused(guarded, case) -> None:
    repo = guarded.repo
    git(repo, "tag", "v0.1.0", "master")
    assert push(repo, "origin", "v0.1.0").returncode == 0
    commit_on(repo, {"x.txt": b"x\n"}, "wip")                            # develop only
    args = {
        "name": ("origin", "test-tag"),
        "unsent": ("origin", "v9.9.9"),
        "delete": ("origin", ":refs/tags/v0.1.0"),
        "force": ("--force", "origin", "v0.1.0"),
    }[case]
    git(repo, "tag", "test-tag", "master")
    git(repo, "tag", "v9.9.9", "develop")
    if case == "force":
        git(repo, "tag", "--force", "v0.1.0", "develop")
    before = git(guarded.bare, "for-each-ref", "--format=%(refname) %(objectname)")
    result = push(repo, *args)
    assert result.returncode != 0
    assert "Push abgelehnt" in result.stderr, result.stderr
    assert git(guarded.bare, "for-each-ref", "--format=%(refname) %(objectname)") == before
