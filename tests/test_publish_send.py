"""Squash commit for an_GitHub_senden without sending (Spec 034, T005, T006)."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from publish_helpers import TEST_EMAIL, TEST_NAME, commit_on, git
from tools.publish import send
from tools.publish.errors import GitError
from tools.publish.settings import Identity

IDENTITY = Identity(TEST_NAME, TEST_EMAIL)
NOW = datetime(2026, 12, 21, 10, 0, 0, tzinfo=timezone.utc)
SKIPPED = ".claude/skills/projekt-sicherung/SKILL.md"


def plan(repo, message: str = "Add things", skipped: tuple[str, ...] = ()) -> send.SendPlan:
    return send.make_plan(repo, skipped, message, IDENTITY, NOW)


# --- make_plan (T005) ----------------------------------------------------------

def test_plan_counts_changes_against_master(send_clone) -> None:
    repo = send_clone.repo
    commit_on(repo, {"new.txt": b"neu\n", "README.md": b"# Anders\n"}, "wip 1")
    commit_on(repo, {}, "wip 2", delete=("src/app.py",))
    result = plan(repo)
    assert result.added == ("new.txt",)
    assert result.modified == ("README.md",)
    assert result.deleted == ("src/app.py",)
    assert result.old_master == git(repo, "rev-parse", "master").strip()
    assert result.develop == git(repo, "rev-parse", "develop").strip()
    assert not result.is_empty


def test_plan_leaves_index_and_working_tree_alone(send_clone) -> None:
    repo = send_clone.repo
    commit_on(repo, {"new.txt": b"neu\n", SKIPPED: b"backup\n"}, "wip")
    index_before = (repo / ".git" / "index").read_bytes()
    status_before = git(repo, "status", "--porcelain")
    result = plan(repo, skipped=(SKIPPED,))
    assert (repo / ".git" / "index").read_bytes() == index_before
    assert git(repo, "status", "--porcelain") == status_before
    assert result.skipped == (SKIPPED,)
    tree_paths = git(repo, "ls-tree", "-r", "--name-only", result.tree).split()
    assert SKIPPED not in tree_paths and "new.txt" in tree_paths


def test_plan_without_changes_is_empty(send_clone) -> None:
    repo = send_clone.repo
    assert plan(repo).is_empty
    commit_on(repo, {SKIPPED: b"backup\n"}, "only the backup tool")
    assert plan(repo, skipped=(SKIPPED,)).is_empty   # FR-003: excluded files are no news


# --- commit_squash and rollback (T006) -----------------------------------------

def test_squash_commit_has_one_parent_the_message_and_utc(send_clone) -> None:
    repo = send_clone.repo
    commit_on(repo, {"a.txt": b"a\n"}, "wip: first try")
    commit_on(repo, {"a.txt": b"b\n"}, "wip: second try")
    result = plan(repo, message="Add a\n\nLonger text.")
    commit = send.commit_squash(repo, result)
    assert git(repo, "rev-parse", "master").strip() == commit
    assert git(repo, "rev-list", "--parents", "-n", "1", commit).split() == [commit, result.old_master]
    assert git(repo, "log", "-1", "--format=%B", commit).strip() == "Add a\n\nLonger text."
    for field in ("%an <%ae>", "%cn <%ce>"):
        assert git(repo, "log", "-1", f"--format={field}", commit).strip() == f"{TEST_NAME} <{TEST_EMAIL}>"
    for field in ("%ad", "%cd"):
        assert git(repo, "log", "-1", "--date=raw", f"--format={field}", commit).strip() \
            == f"{int(NOW.timestamp())} +0000"
    assert git(repo, "rev-parse", f"{commit}^{{tree}}").strip() == result.tree
    assert git(repo, "branch", "--show-current").strip() == "develop"


def test_rollback_restores_master(send_clone) -> None:
    repo = send_clone.repo
    commit_on(repo, {"a.txt": b"a\n"}, "wip")
    result = plan(repo)
    commit = send.commit_squash(repo, result)
    send.rollback(repo, result, commit)
    assert git(repo, "rev-parse", "master").strip() == result.old_master


def test_rollback_does_not_overwrite_a_moved_master(send_clone) -> None:
    repo = send_clone.repo
    commit_on(repo, {"a.txt": b"a\n"}, "wip")
    result = plan(repo)
    commit = send.commit_squash(repo, result)
    develop = git(repo, "rev-parse", "develop").strip()
    git(repo, "update-ref", "refs/heads/master", develop)
    with pytest.raises(GitError):
        send.rollback(repo, result, commit)
    assert git(repo, "rev-parse", "master").strip() == develop


def test_commit_squash_refuses_when_master_moved_meanwhile(send_clone) -> None:
    repo = send_clone.repo
    commit_on(repo, {"a.txt": b"a\n"}, "wip")
    result = plan(repo)
    git(repo, "update-ref", "refs/heads/master", git(repo, "rev-parse", "develop").strip())
    with pytest.raises(GitError):
        send.commit_squash(repo, result)
