"""Reading the project and building the new repository (Spec 033, T004, T010, T011, T029)."""

from __future__ import annotations

import os
import stat
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

from publish_helpers import (
    TEST_EMAIL,
    TEST_NAME,
    git,
    make_repo,
    snapshot_repo,
)
from tools.publish import build, source
from tools.publish.errors import UsageError
from tools.publish.settings import Identity

NO_SYMLINKS = sys.platform == "win32"
IDENTITY = Identity(TEST_NAME, TEST_EMAIL)
NOW = datetime(2026, 12, 20, 13, 0, 0, tzinfo=timezone.utc)


def sample_repo(tmp_path: Path) -> Path:
    return make_repo(
        tmp_path,
        {
            "README.md": b"# Test\n",
            "src/pkg/mod.py": b"print('x')\n",
            "tools/run.sh": ("100755", b"#!/bin/sh\necho hi\n"),
            "docs/mit leerzeichen und ümlaut.md": "Grüße\n".encode(),
            ".claude/skills/projekt-sicherung/SKILL.md": b"secret tool\n",
            "test_data/bin.dat": bytes(range(256)),
        },
        ignored=("ignored.txt",),
        symlinks=None if NO_SYMLINKS else {"link-to-readme": "README.md"},
    )


# --- source (T004) ------------------------------------------------------------

def test_read_source_lists_every_file_of_head_with_mode_blob_and_content(git_env, tmp_path) -> None:
    repo = sample_repo(tmp_path)
    (repo / "ignored.txt").write_text("ignored\n", encoding="utf-8")
    (repo / "untracked-but-ignored").mkdir()
    files = {f.path: f for f in source.read_source(repo)}
    assert "ignored.txt" not in files
    assert files["tools/run.sh"].mode == "100755"
    assert files["README.md"].mode == "100644"
    assert files["README.md"].data == b"# Test\n"
    assert files["docs/mit leerzeichen und ümlaut.md"].data == "Grüße\n".encode()
    assert files["test_data/bin.dat"].data == bytes(range(256))
    assert files["README.md"].blob == git(repo, "rev-parse", "HEAD:README.md").strip()
    if not NO_SYMLINKS:
        assert files["link-to-readme"].mode == "120000"
        assert files["link-to-readme"].data == b"README.md"


def test_submodule_is_a_usage_error(git_env, tmp_path) -> None:
    repo = make_repo(tmp_path, {"a.txt": b"a\n"})
    blob = git(repo, "rev-parse", "HEAD").strip()
    git(repo, "update-index", "--add", "--cacheinfo", f"160000,{blob},sub")
    git(repo, "commit", "--quiet", "-m", "sub")
    with pytest.raises(UsageError, match="Submodul"):
        source.read_source(repo)


def test_branch_head_and_dirty_paths(git_env, tmp_path) -> None:
    repo = make_repo(tmp_path, {"a.txt": b"a\n", "b.txt": b"b\n"}, ignored=("*.log",))
    assert source.current_branch(repo) == "master"
    assert source.head_commit(repo) == git(repo, "rev-parse", "HEAD").strip()
    assert source.dirty_paths(repo) == []
    (repo / "x.log").write_text("ignored\n", encoding="utf-8")
    assert source.dirty_paths(repo) == []
    (repo / "a.txt").write_text("changed\n", encoding="utf-8")
    (repo / "b.txt").write_text("staged\n", encoding="utf-8")
    git(repo, "add", "b.txt")
    (repo / "new file.txt").write_text("new\n", encoding="utf-8")
    assert sorted(source.dirty_paths(repo)) == ["a.txt", "b.txt", "new file.txt"]
    git(repo, "checkout", "--quiet", "--detach")
    assert source.current_branch(repo) is None


def test_reading_leaves_the_project_unchanged(git_env, tmp_path) -> None:
    repo = sample_repo(tmp_path)
    (repo / "README.md").write_text("changed\n", encoding="utf-8")
    before = snapshot_repo(repo)
    time.sleep(0.01)
    source.read_source(repo)
    source.current_branch(repo)
    source.head_commit(repo)
    source.dirty_paths(repo)
    assert snapshot_repo(repo) == before


def test_project_root_and_missing_repository(git_env, tmp_path) -> None:
    repo = sample_repo(tmp_path)
    assert source.project_root(repo / "src") == repo.resolve()
    outside = tmp_path / "outside"
    outside.mkdir()
    with pytest.raises(UsageError, match="kein Git-Repo"):
        source.project_root(outside)


# --- build_repo (T010) ------------------------------------------------------

def built(tmp_path: Path, message: str = "Initial public release") -> tuple[Path, Path, list[source.SourceFile], str]:
    repo = sample_repo(tmp_path)
    kept = [f for f in source.read_source(repo) if not f.path.startswith(".claude/skills/projekt-sicherung/")]
    target = tmp_path / "target"
    created = build.prepare_target(target)
    assert created
    commit = build.build_repo(target, kept, IDENTITY, message, NOW)
    return repo, target, kept, commit


def test_build_repo_writes_exactly_one_commit_on_master(git_env, tmp_path) -> None:
    repo, target, kept, commit = built(tmp_path)
    assert git(target, "rev-list", "--count", "--all").strip() == "1"
    assert git(target, "rev-parse", "HEAD").strip() == commit
    assert git(target, "symbolic-ref", "HEAD").strip() == "refs/heads/master"
    assert git(target, "for-each-ref", "--format=%(refname)").split() == ["refs/heads/master"]
    assert git(target, "remote").strip() == ""
    assert git(target, "log", "-1", "--format=%P").strip() == ""


def test_build_repo_keeps_paths_modes_and_blobs(git_env, tmp_path) -> None:
    repo, target, kept, commit = built(tmp_path)
    lines = git(target, "ls-tree", "-r", "-z", "HEAD").split("\0")[:-1]
    entries = set()
    for line in lines:
        meta, path = line.split("\t", 1)
        mode, _, blob = meta.split()
        entries.add((path, mode, blob))
    assert entries == {(f.path, f.mode, f.blob) for f in kept}
    assert not any(p.startswith(".claude/skills/projekt-sicherung/") for p, _, _ in entries)
    assert "ignored.txt" not in {p for p, _, _ in entries}
    if not NO_SYMLINKS:
        assert ("link-to-readme", "120000", git(repo, "rev-parse", "HEAD:link-to-readme").strip()) in entries
        assert os.readlink(target / "link-to-readme") == "README.md"
    if os.name != "nt":   # Windows has no executable bit; the mode in git is checked above
        assert (target / "tools/run.sh").stat().st_mode & stat.S_IXUSR
    assert (target / "docs/mit leerzeichen und ümlaut.md").read_bytes() == "Grüße\n".encode()


def test_build_repo_uses_the_identity_utc_time_and_message(git_env, tmp_path) -> None:
    repo, target, kept, commit = built(tmp_path, message="Initial public release")
    log = git(target, "log", "-1", "--format=%an|%ae|%cn|%ce|%ad|%cd|%B", "--date=raw")
    an, ae, cn, ce, ad, cd, body = log.split("|", 6)
    assert (an, ae, cn, ce) == (TEST_NAME, TEST_EMAIL, TEST_NAME, TEST_EMAIL)
    assert ad == cd == f"{int(NOW.timestamp())} +0000"
    assert body.strip() == "Initial public release"
    assert git(repo, "rev-parse", "HEAD").strip()[:7] not in body


def test_build_repo_sets_config_only_in_the_target(git_env, tmp_path) -> None:
    repo, target, kept, commit = built(tmp_path)
    assert git(target, "config", "--local", "user.name").strip() == TEST_NAME
    assert git(target, "config", "--local", "user.email").strip() == TEST_EMAIL
    assert git(target, "config", "--local", "core.autocrlf").strip() == "false"
    assert TEST_EMAIL not in (repo / ".git" / "config").read_text(encoding="utf-8")
    assert TEST_EMAIL not in git_env.read_text(encoding="utf-8")


def test_build_repo_leaves_a_clean_worktree_and_the_project_unchanged(git_env, tmp_path) -> None:
    repo = sample_repo(tmp_path)
    before = snapshot_repo(repo)
    kept = source.read_source(repo)
    target = tmp_path / "target"
    build.prepare_target(target)
    build.build_repo(target, kept, IDENTITY, "Initial public release", NOW)
    assert git(target, "status", "--porcelain").strip() == ""
    assert (target / "README.md").read_bytes() == b"# Test\n"
    assert snapshot_repo(repo) == before


def test_cross_check_detects_a_differing_tree(git_env, tmp_path, monkeypatch) -> None:
    repo = sample_repo(tmp_path)
    kept = source.read_source(repo)
    target = tmp_path / "target"
    build.prepare_target(target)
    real = build.fast_import_stream
    monkeypatch.setattr(build, "fast_import_stream", lambda files, *a: real(files[1:], *a))
    with pytest.raises(UsageError, match="Gegenprüfung"):
        build.build_repo(target, kept, IDENTITY, "Initial public release", NOW)


# --- target folder and cleanup (T011, T026) ---------------------------------

def test_prepare_target_reports_whether_it_created_the_folder(tmp_path) -> None:
    assert build.prepare_target(tmp_path / "new") is True
    empty = tmp_path / "empty"
    empty.mkdir()
    assert build.prepare_target(empty) is False


@pytest.mark.parametrize("failure", [RuntimeError("fast-import kaputt"), KeyboardInterrupt()])
def test_failure_removes_a_created_target(git_env, tmp_path, monkeypatch, failure) -> None:
    repo = sample_repo(tmp_path)
    kept = source.read_source(repo)
    target = tmp_path / "target"

    def broken(*args, **kwargs):
        raise failure

    monkeypatch.setattr(build, "fast_import_stream", broken)
    with pytest.raises(type(failure)):
        build.build_into(target, kept, IDENTITY, "m", NOW)
    assert not target.exists()


def test_failure_empties_a_target_that_was_empty_before(git_env, tmp_path, monkeypatch) -> None:
    repo = sample_repo(tmp_path)
    kept = source.read_source(repo)
    target = tmp_path / "target"
    target.mkdir()

    def broken(*args, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(build, "verify", broken)
    with pytest.raises(KeyboardInterrupt):
        build.build_into(target, kept, IDENTITY, "m", NOW)
    assert target.is_dir()
    assert list(target.iterdir()) == []


def test_cleanup_removes_read_only_object_files(tmp_path) -> None:
    target = tmp_path / "target"
    objects = target / ".git" / "objects" / "ab"
    objects.mkdir(parents=True)
    obj = objects / "cdef"
    obj.write_bytes(b"x")
    obj.chmod(stat.S_IREAD)
    objects.chmod(stat.S_IREAD | stat.S_IEXEC)
    build.cleanup_target(target, created=True)
    assert not target.exists()


@pytest.mark.parametrize("case", ["inside", "not-empty", "file"])
def test_check_target_rejects_unsuitable_folders(git_env, tmp_path, case) -> None:
    repo = make_repo(tmp_path, {"a.txt": b"a\n"})
    if case == "inside":
        target = repo / "sub" / "target"
    elif case == "not-empty":
        target = tmp_path / "full"
        target.mkdir()
        (target / "x").write_text("x", encoding="utf-8")
    else:
        target = tmp_path / "file"
        target.write_text("x", encoding="utf-8")
    with pytest.raises(UsageError, match="Zielordner"):
        build.check_target(target, repo)


def test_check_target_accepts_new_and_empty_folders_outside(git_env, tmp_path) -> None:
    repo = make_repo(tmp_path, {"a.txt": b"a\n"})
    build.check_target(tmp_path / "new" / "deeper", repo)
    (tmp_path / "empty").mkdir()
    build.check_target(tmp_path / "empty", repo)


# --- runtime on the real project (T029, only on request) -------------------

@pytest.mark.skipif(os.environ.get("CMD_PS_SLOW") != "1", reason="nur mit CMD_PS_SLOW=1 (SC-001)")
def test_scan_of_the_whole_project_takes_less_than_two_minutes() -> None:
    from tools.publish import rules, scan

    project = Path(__file__).resolve().parent.parent
    started = time.monotonic()
    kept, _, _ = rules.apply_exclusions(source.read_source(project))
    report = scan.scan(kept, ("nobody-here",), ("Nie vorkommender Suchbegriff",), rules.ALLOW)
    seconds = time.monotonic() - started
    print(f"Prüfung: {report.files} Dateien, {report.bytes_scanned / 2**30:.2f} GiB, {seconds:.1f} s")
    assert seconds < 120


# --- source helpers for Spec 034 (T003) ---------------------------------------

def test_read_source_reads_another_revision(git_env, tmp_path) -> None:
    repo = make_repo(tmp_path, {"a.txt": b"eins\n"})
    git(repo, "switch", "--quiet", "-c", "develop")
    (repo / "b.txt").write_bytes(b"zwei\n")
    git(repo, "add", "b.txt")
    git(repo, "commit", "--quiet", "-m", "b")
    git(repo, "switch", "--quiet", "master")
    assert [f.path for f in source.read_source(repo)] == ["a.txt"]
    assert [f.path for f in source.read_source(repo, "refs/heads/develop")] == ["a.txt", "b.txt"]


def test_rev_parse_is_ancestor_and_remote_url(git_env, tmp_path) -> None:
    repo = make_repo(tmp_path, {"a.txt": b"eins\n"})
    first = source.rev_parse(repo, "refs/heads/master")
    assert first == git(repo, "rev-parse", "HEAD").strip()
    assert source.rev_parse(repo, "refs/heads/develop") is None
    (repo / "a.txt").write_bytes(b"neu\n")
    git(repo, "commit", "--quiet", "-am", "zwei")
    second = source.rev_parse(repo, "refs/heads/master")
    assert source.is_ancestor(repo, first, second)
    assert not source.is_ancestor(repo, second, first)
    assert source.remote_url(repo) is None
    git(repo, "remote", "add", "origin", "https://example.org/x.git")
    git(repo, "config", "url./elsewhere.insteadOf", "https://example.org/")
    assert source.remote_url(repo) == "https://example.org/x.git"   # raw, without insteadOf
