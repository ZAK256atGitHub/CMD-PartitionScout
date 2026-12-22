"""Release command release_erstellen (Spec 038, T006; contracts/release-command.md).

Every test works on a clone with a bare repository as "GitHub" (publish_helpers,
research R14); nothing goes over the network.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from publish_helpers import (
    REPO_ROOT,
    TEST_EMAIL,
    TEST_NAME,
    Clone,
    commit_on,
    git,
    make_clone,
    private_address,
    remote_refs,
    write_settings,
)
from tools.publish import cli, release

pytestmark = pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib ab Python 3.11")

TAG = "v0.1.0"


def pyproject(version: str) -> bytes:
    return f'[project]\nname = "cmd-partitionscout"\nversion = "{version}"\n'.encode()


@pytest.fixture
def release_clone(git_env: Path, publish_settings: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Clone:
    """Clone on develop, master sent, version 0.1.0; the hook finds ``tools`` through PYTHONPATH."""
    clone = make_clone(tmp_path, git_env, {"README.md": b"# Projekt\n", "pyproject.toml": pyproject("0.1.0")})
    monkeypatch.setenv("PYTHONPATH", str(REPO_ROOT))
    monkeypatch.chdir(clone.repo)
    return clone


def run(*args: str) -> int:
    return cli.main(["release_erstellen", *args])


def tags(repo: Path) -> list[str]:
    return git(repo, "tag", "--list").split()


def remote_tags(bare: Path) -> list[str]:
    return [ref for ref in remote_refs(bare) if ref.startswith("refs/tags/")]


def send_master(repo: Path, files: dict[str, bytes], message: str) -> None:
    """New commit on master, pushed to the bare repository (before the guard exists)."""
    git(repo, "switch", "--quiet", "master")
    commit_on(repo, files, message)
    git(repo, "push", "--quiet", "origin", "master")
    git(repo, "switch", "--quiet", "develop")


def test_release_tags_the_sent_master_and_pushes_only_the_tag(release_clone, capfd) -> None:
    repo, bare = release_clone.repo, release_clone.bare
    branches_before = [ref for ref in remote_refs(bare) if not ref.startswith("refs/tags/")]
    master = git(repo, "rev-parse", "master").strip()
    assert run("--yes") == 0
    out = capfd.readouterr().out
    assert "Version:   0.1.0" in out and f"Tag {TAG} gesendet" in out, out
    assert remote_tags(bare) == [f"refs/tags/{TAG}"]
    assert git(bare, "cat-file", "-t", TAG).strip() == "tag"                 # annotated
    assert git(bare, "rev-parse", f"{TAG}^{{commit}}").strip() == master
    tagger = git(bare, "for-each-ref", "--format=%(taggername) %(taggeremail)", f"refs/tags/{TAG}").strip()
    assert tagger == f"{TEST_NAME} <{TEST_EMAIL}>"                           # never the global identity
    assert "CMD PartitionScout 0.1.0" in git(bare, "tag", "-l", "--format=%(contents)", TAG)
    assert [ref for ref in remote_refs(bare) if not ref.startswith("refs/tags/")] == branches_before


def test_local_master_ahead_of_github_is_refused(release_clone, capfd) -> None:
    repo = release_clone.repo
    git(repo, "switch", "--quiet", "master")
    commit_on(repo, {"neu.txt": b"neu\n"}, "not sent")
    git(repo, "switch", "--quiet", "develop")
    assert run("--yes") == 2
    assert "nicht gesendet" in capfd.readouterr().err
    assert tags(repo) == [] and remote_tags(release_clone.bare) == []


def test_github_ahead_of_local_master_is_refused(release_clone, capfd) -> None:
    repo = release_clone.repo
    git(repo, "switch", "--quiet", "-c", "elsewhere", "master")
    commit_on(repo, {"neu.txt": b"neu\n"}, "sent from elsewhere")
    git(repo, "push", "--quiet", "origin", "elsewhere:master")
    git(repo, "switch", "--quiet", "develop")
    git(repo, "update-ref", "refs/remotes/origin/master", "master")       # stale tracking ref; fetch must fix it
    assert run("--yes") == 2
    assert "GitHub ist weiter" in capfd.readouterr().err
    assert remote_tags(release_clone.bare) == []


@pytest.mark.parametrize("version", ["0.1", "0.1.0-beta"])
def test_invalid_version_is_refused(release_clone, capfd, version) -> None:
    send_master(release_clone.repo, {"pyproject.toml": pyproject(version)}, "bad version")
    assert run("--yes") == 2
    assert "MAJOR.MINOR.PATCH" in capfd.readouterr().err
    assert tags(release_clone.repo) == []


def test_existing_local_tag_is_refused(release_clone, capfd) -> None:
    git(release_clone.repo, "tag", TAG, "master")
    assert run("--yes") == 2
    assert f"Tag {TAG} gibt es schon" in capfd.readouterr().err
    assert remote_tags(release_clone.bare) == []


def test_tag_that_exists_only_on_github_is_refused(release_clone, capfd) -> None:
    repo = release_clone.repo
    git(repo, "tag", TAG, "master")
    git(repo, "push", "--quiet", "origin", TAG)
    git(repo, "tag", "-d", TAG)
    assert run("--yes") == 2
    assert f"Tag {TAG} gibt es schon" in capfd.readouterr().err
    assert tags(repo) == []


def test_missing_identity_is_refused(release_clone, tmp_path, monkeypatch, capfd) -> None:
    monkeypatch.setenv("CMD_PS_PUBLISH_CONFIG", str(write_settings(tmp_path / "p.toml", identity=False)))
    assert run("--yes") == 2
    assert "Identität" in capfd.readouterr().err
    assert tags(release_clone.repo) == []


def test_wrong_origin_is_refused(release_clone, capfd) -> None:
    git(release_clone.repo, "remote", "set-url", "origin", "https://example.org/other.git")
    assert run("--yes") == 2
    assert "origin" in capfd.readouterr().err


@pytest.mark.parametrize("reply", ["n", "", EOFError()])
def test_declining_creates_nothing(release_clone, answer, capfd, reply) -> None:
    answer(reply)
    assert run() == 0
    out = capfd.readouterr().out
    assert f"Release {TAG} erstellen? [j/N]" in out and "Kein Release erstellt" in out
    assert tags(release_clone.repo) == [] and remote_tags(release_clone.bare) == []


def test_confirming_creates_the_tag(release_clone, answer) -> None:
    answer("j")
    assert run() == 0
    assert remote_tags(release_clone.bare) == [f"refs/tags/{TAG}"]


def test_failed_push_takes_the_local_tag_back(release_clone, monkeypatch, capfd) -> None:
    monkeypatch.setattr(release, "push_tag", lambda repo, tag: False)
    assert run("--yes") == 3
    assert "entfernt" in capfd.readouterr().err
    assert tags(release_clone.repo) == [] and remote_tags(release_clone.bare) == []


def test_interrupted_push_takes_the_local_tag_back(release_clone, monkeypatch, capfd) -> None:
    def interrupt(repo: Path, tag: str) -> bool:
        raise KeyboardInterrupt
    monkeypatch.setattr(release, "push_tag", interrupt)
    assert run("--yes") == 130
    assert tags(release_clone.repo) == []


def test_refused_push_through_the_guard_takes_the_tag_back(release_clone, capfd) -> None:
    """The real hook scans the tagged state; a finding refuses the push (sent before the guard existed)."""
    send_master(release_clone.repo, {"kontakt.txt": f"Kontakt: {private_address()}\n".encode()}, "leak")
    assert run("--yes") == 3
    err = capfd.readouterr().err
    assert "Fund" in err and "entfernt" in err, err
    assert tags(release_clone.repo) == [] and remote_tags(release_clone.bare) == []
