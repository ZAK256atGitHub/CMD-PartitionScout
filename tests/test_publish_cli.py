"""Command line of the publishing tool (Spec 033, T012, T019, T023, T024)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from publish_helpers import (
    SKIPPED_BACKUP,
    TEST_AUTHOR,
    TEST_EMAIL,
    TEST_TERM,
    commit_on,
    git,
    make_clone,
    make_repo,
    private_address,
    remote_log,
    remote_refs,
    snapshot_repo,
    write_settings,
    xz_bytes,
)
from tools.publish import cli, guard, send

REPO = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib ab Python 3.11")


@pytest.fixture
def project(git_env, tmp_path, monkeypatch) -> Path:
    repo = make_repo(tmp_path, {
        "README.md": b"# Projekt\n",
        "src/app.py": b"print('hallo')\n",
        ".claude/skills/projekt-sicherung/SKILL.md": b"backup tool\n",
    }, ignored=("*.log",))
    monkeypatch.chdir(repo)
    return repo


def run(*args: str) -> int:
    return cli.main(list(args))


# --- build: success (T012) --------------------------------------------------

def test_build_prints_the_summary(project, publish_settings, tmp_path, capsys) -> None:
    before = snapshot_repo(project)
    target = tmp_path / "public"
    assert run("build", str(target)) == 0
    out = capsys.readouterr().out
    commit = git(target, "rev-parse", "HEAD").strip()
    source_commit = git(project, "rev-parse", "HEAD").strip()
    assert f"Neues Repo erzeugt: {target}" in out
    assert "Dateien:        3 (" in out      # README, app.py, .gitignore
    assert ".claude/skills/projekt-sicherung/SKILL.md" in out
    assert commit in out and source_commit in out
    assert TEST_AUTHOR in out
    assert "+0000" in out
    assert "Prüfung:        0 Funde" in out
    assert "git remote add origin https://github.com/ZAK256atGitHub/CMD-PartitionScout.git" in out
    assert "git push -u origin master" in out
    assert snapshot_repo(project) == before


def test_build_reports_stale_exclusions_as_hint(git_env, publish_settings, tmp_path, monkeypatch, capsys) -> None:
    repo = make_repo(tmp_path, {"README.md": b"x\n"})
    monkeypatch.chdir(repo)
    assert run("build", str(tmp_path / "public")) == 0
    assert "Hinweis: Ausnahme .claude/skills/projekt-sicherung/ trifft keine Datei" in capsys.readouterr().out


def test_build_message_argument(project, publish_settings, tmp_path) -> None:
    target = tmp_path / "public"
    assert run("build", str(target), "--message", "First release") == 0
    assert git(target, "log", "-1", "--format=%B").strip() == "First release"


def test_help_runs_as_module() -> None:
    result = subprocess.run([sys.executable, "-m", "tools.publish", "--help"], cwd=REPO,
                            capture_output=True, encoding="utf-8", errors="replace", check=False)
    assert result.returncode == 0
    assert "check" in result.stdout and "build" in result.stdout


# --- check and findings (T019) ----------------------------------------------

def test_check_without_findings(project, publish_settings, capsys) -> None:
    assert run("check") == 0
    out = capsys.readouterr().out
    assert "0 Funde" in out


def test_check_lists_all_findings_and_returns_1(git_env, publish_settings, tmp_path, monkeypatch, capsys) -> None:
    repo = make_repo(tmp_path, {
        "docs/a.md": b"Kontakt: " + private_address().encode() + b"\n",
        "docs/b.md": b"\n" + TEST_TERM.encode() + b"\n",
        "img/c.dhd.xz": xz_bytes(b"\x00" * 16 + private_address().encode()),
    })
    monkeypatch.chdir(repo)
    assert run("check") == 1
    err = capsys.readouterr().err
    assert "3 Funde" in err
    assert "docs/a.md:1" in err and "email" in err and private_address() in err
    assert "docs/b.md:2" in err and "Suchbegriff Nr. 1" in err
    assert "img/c.dhd.xz @0x10 (entpackt)" in err
    assert TEST_TERM not in err


def test_check_on_a_dirty_tree_checks_head_and_says_so(project, publish_settings, capsys) -> None:
    (project / "README.md").write_text(private_address(), encoding="utf-8")
    assert run("check") == 0
    assert "geprüft wird der Stand von HEAD" in capsys.readouterr().out


def test_check_without_search_terms_runs_with_a_hint(project, tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setenv("CMD_PS_PUBLISH_CONFIG", str(write_settings(tmp_path / "p.toml", terms=())))
    assert run("check") == 0
    assert "persönliche Suchbegriffe wurden nicht geprüft" in capsys.readouterr().out


def test_build_with_findings_creates_nothing(git_env, publish_settings, tmp_path, monkeypatch, capsys) -> None:
    repo = make_repo(tmp_path, {"a.md": private_address().encode()})
    monkeypatch.chdir(repo)
    before = snapshot_repo(repo)
    target = tmp_path / "public"
    empty = tmp_path / "empty"
    empty.mkdir()
    assert run("build", str(target)) == 1
    assert run("build", str(empty)) == 1
    assert not target.exists()
    assert list(empty.iterdir()) == []
    assert "Kein Repo erzeugt" in capsys.readouterr().err
    assert snapshot_repo(repo) == before


# --- preconditions (T023) ---------------------------------------------------

def expect_usage_error(capsys, *args: str, message: str) -> None:
    assert run(*args) == 2
    err = capsys.readouterr().err
    assert message in err, err


def test_wrong_branch(git_env, publish_settings, tmp_path, monkeypatch, capsys) -> None:
    repo = make_repo(tmp_path, {"a.txt": b"a\n"}, branch="develop")
    monkeypatch.chdir(repo)
    expect_usage_error(capsys, "build", str(tmp_path / "t"), message="Branch „develop“")
    assert not (tmp_path / "t").exists()


def test_dirty_tree_names_the_files(project, publish_settings, tmp_path, capsys) -> None:
    before_target = tmp_path / "t"
    (project / "README.md").write_text("changed\n", encoding="utf-8")
    (project / "src" / "app.py").write_text("staged\n", encoding="utf-8")
    git(project, "add", "src/app.py")
    (project / "neu.txt").write_text("new\n", encoding="utf-8")
    (project / "egal.log").write_text("ignored\n", encoding="utf-8")
    assert run("build", str(before_target)) == 2
    err = capsys.readouterr().err
    assert "nicht sauber" in err
    for name in ("README.md", "src/app.py", "neu.txt"):
        assert name in err
    assert "egal.log" not in err
    assert not before_target.exists()


@pytest.mark.parametrize("missing", ["file", "terms"])
def test_build_needs_search_terms(project, tmp_path, monkeypatch, capsys, missing) -> None:
    if missing == "file":
        monkeypatch.setenv("HOME", str(tmp_path / "home"))
        monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    else:
        monkeypatch.setenv("CMD_PS_PUBLISH_CONFIG", str(write_settings(tmp_path / "p.toml", terms=())))
    expect_usage_error(capsys, "build", str(tmp_path / "t"), "--author", TEST_AUTHOR,
                       message="Keine persönlichen Suchbegriffe")
    assert not (tmp_path / "t").exists()


def test_build_prints_a_normalised_quoted_target(project, publish_settings, tmp_path, capsys) -> None:
    (tmp_path / "with space").mkdir()
    given = tmp_path / "with space" / ".." / "pub lic"
    assert run("build", str(given)) == 0
    out = capsys.readouterr().out
    expected = tmp_path / "pub lic"
    assert f"Neues Repo erzeugt: {expected}" in out
    assert f"  cd {cli.shell_path(expected)}" in out
    assert ".." not in out
    assert cli.shell_path(expected) != str(expected)   # quoted because of the space


def test_build_without_search_terms_needs_the_explicit_flag(project, tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setenv("CMD_PS_PUBLISH_CONFIG", str(write_settings(tmp_path / "p.toml", terms=())))
    expect_usage_error(capsys, "build", str(tmp_path / "t"), "--author", TEST_AUTHOR, message="--no-search-terms")
    assert not (tmp_path / "t").exists()
    assert run("build", str(tmp_path / "t"), "--author", TEST_AUTHOR, "--no-search-terms") == 0
    out = capsys.readouterr().out
    assert "persönliche Suchbegriffe wurden nicht geprüft" in out
    assert "persönliche Suchbegriffe: keine (--no-search-terms)" in out
    assert (tmp_path / "t" / ".git").is_dir()


def test_identity_is_not_taken_from_the_git_configuration(project, tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setenv("CMD_PS_PUBLISH_CONFIG", str(write_settings(tmp_path / "p.toml", identity=False)))
    expect_usage_error(capsys, "build", str(tmp_path / "t"), message="--author")


@pytest.mark.parametrize("author, message", [
    ("Your Name <you" + "@example.com>", "Platzhalter"),
    ("ZAK256 <jemand" + "@example.org>", "No-Reply"),
    ("kaputt", "Name <E-Mail>"),
])
def test_invalid_author(project, publish_settings, tmp_path, capsys, author, message) -> None:
    expect_usage_error(capsys, "build", str(tmp_path / "t"), "--author", author, message=message)


@pytest.mark.parametrize("case", ["inside", "not-empty", "file"])
def test_unsuitable_target(project, publish_settings, tmp_path, capsys, case) -> None:
    if case == "inside":
        target = project / "out"
    elif case == "not-empty":
        target = tmp_path / "full"
        target.mkdir()
        (target / "x").write_text("x", encoding="utf-8")
    else:
        target = tmp_path / "file"
        target.write_text("x", encoding="utf-8")
    expect_usage_error(capsys, "build", str(target), message="Zielordner")
    assert not (project / "out").exists()


def test_submodule(project, publish_settings, tmp_path, capsys) -> None:
    head = git(project, "rev-parse", "HEAD").strip()
    git(project, "update-index", "--add", "--cacheinfo", f"160000,{head},sub")
    git(project, "commit", "--quiet", "-m", "sub")
    (project / "sub").mkdir()  # an uninitialised submodule is an empty folder
    expect_usage_error(capsys, "build", str(tmp_path / "t"), message="Submodul")
    assert not (tmp_path / "t").exists()


def test_not_a_repository(git_env, publish_settings, tmp_path, monkeypatch, capsys) -> None:
    folder = tmp_path / "plain"
    folder.mkdir()
    monkeypatch.chdir(folder)
    expect_usage_error(capsys, "check", message="kein Git-Repo")


def test_git_missing(project, publish_settings, monkeypatch, capsys) -> None:
    monkeypatch.setenv("PATH", "")
    expect_usage_error(capsys, "check", message="git")


def test_explicit_config_must_exist(project, tmp_path, capsys) -> None:
    expect_usage_error(capsys, "check", "--config", str(tmp_path / "fehlt.toml"), message="nicht gefunden")


# --- identity source (T024) -------------------------------------------------

def test_author_argument_wins_and_is_stored_only_in_the_target(project, publish_settings, tmp_path, git_env) -> None:
    other = "Andere Person <999+andere" + "@users.noreply.github.com>"
    target = tmp_path / "public"
    assert run("build", str(target), "--author", other) == 0
    assert git(target, "log", "-1", "--format=%an <%ae>").strip() == other
    assert git(target, "config", "--local", "user.name").strip() == "Andere Person"
    assert "andere" not in (project / ".git" / "config").read_text(encoding="utf-8")
    assert "andere" not in git_env.read_text(encoding="utf-8")


def test_identity_from_settings(project, publish_settings, tmp_path) -> None:
    target = tmp_path / "public"
    assert run("build", str(target)) == 0
    assert git(target, "log", "-1", "--format=%ae").strip() == TEST_EMAIL


# --- an_GitHub_senden (Spec 034, T007, T015, T019–T021) -----------------------

SEND = "an_GitHub_senden"


def head(repo: Path, ref: str) -> str:
    return git(repo, "rev-parse", ref).strip()


def send_yes(message: str = "Add the feature", *extra: str) -> int:
    return run(SEND, message, "--yes", *extra)


def test_send_puts_one_commit_on_github(send_clone, capsys) -> None:
    repo, bare = send_clone.repo, send_clone.bare
    old = head(repo, "master")
    commit_on(repo, {"new.txt": b"neu\n"}, "wip: first secret attempt")
    commit_on(repo, {"new.txt": b"fertig\n", "README.md": b"# Anders\n"}, "wip: second attempt")
    assert send_yes("Add the feature") == 0
    log = remote_log(bare)
    assert len(log) == 2
    sha, author, dates, message = log[0]
    assert message == "Add the feature"            # none of the develop messages (US1 Szenario 2)
    assert author == TEST_AUTHOR
    assert dates.endswith(" +0000") and dates.split("|")[0].endswith(" +0000")
    assert head(bare, f"{sha}^") == old
    assert remote_refs(bare) == ["refs/heads/master"]   # SC-003
    out = capsys.readouterr().out
    for text in ("Gesendet: master", "Add the feature", TEST_AUTHOR, "+0000", "1 neu, 1 geändert, 0 gelöscht",
                 "0 Funde", "master in develop übernommen"):
        assert text in out, out


def test_after_sending_develop_contains_master_and_the_next_call_has_nothing_new(send_clone, capsys) -> None:
    repo = send_clone.repo
    commit_on(repo, {"new.txt": b"neu\n"}, "wip")
    assert send_yes() == 0
    assert git(repo, "branch", "--show-current").strip() == "develop"
    assert git(repo, "status", "--porcelain") == ""
    assert git(repo, "merge-base", "--is-ancestor", "master", "develop") == ""
    capsys.readouterr()
    assert send_yes("Again") == 0
    assert "Nichts Neues" in capsys.readouterr().out
    assert len(remote_log(send_clone.bare)) == 2


def test_two_rounds_without_conflict(send_clone) -> None:
    repo = send_clone.repo
    commit_on(repo, {"a.txt": b"eins\n"}, "wip 1")
    assert send_yes("Round one") == 0
    commit_on(repo, {"a.txt": b"zwei\n"}, "wip 2")       # same line changed again (SC-005)
    assert send_yes("Round two") == 0
    assert [entry[3] for entry in remote_log(send_clone.bare)] == ["Round two", "Round one",
                                                                     "Initial public release"]
    assert git(send_clone.bare, "show", "master:a.txt") == "zwei\n"


def test_send_changes_no_git_settings_and_no_other_refs(send_clone, git_env) -> None:
    repo = send_clone.repo
    commit_on(repo, {"a.txt": b"a\n"}, "wip")
    git(repo, "tag", "v1")
    guard.install(repo)
    global_before = git_env.read_bytes()
    local_before = (repo / ".git" / "config").read_bytes()
    refs_before = {line for line in git(repo, "for-each-ref", "--format=%(refname) %(objectname)").splitlines()
                   if not line.startswith(("refs/heads/master ", "refs/heads/develop ", "refs/remotes/"))}
    assert send_yes() == 0
    assert git_env.read_bytes() == global_before and (repo / ".git" / "config").read_bytes() == local_before
    refs_after = {line for line in git(repo, "for-each-ref", "--format=%(refname) %(objectname)").splitlines()
                  if not line.startswith(("refs/heads/master ", "refs/heads/develop ", "refs/remotes/"))}
    assert refs_after == refs_before                     # FR-013
    assert "refs/tags/v1" not in remote_refs(send_clone.bare)   # FR-007


@pytest.mark.parametrize(("reply", "sent"), [("n", False), ("", False), ("j", True), (" Ja ", True)])
def test_confirmation(send_clone, answer, capsys, reply, sent) -> None:
    repo = send_clone.repo
    old = head(repo, "master")
    commit_on(repo, {"a.txt": b"a\n"}, "wip")
    answer(reply)
    assert run(SEND, "Add a") == 0
    assert "Senden? [j/N]" in capsys.readouterr().out
    assert (head(repo, "master") != old) is sent
    assert (head(send_clone.bare, "master") != old) is sent


def test_confirmation_without_terminal_does_not_send(send_clone, answer) -> None:
    old = head(send_clone.repo, "master")
    commit_on(send_clone.repo, {"a.txt": b"a\n"}, "wip")
    answer(EOFError())
    assert run(SEND, "Add a") == 0
    assert head(send_clone.repo, "master") == old == head(send_clone.bare, "master")


def test_send_installs_the_guard_and_says_so(send_clone, capsys) -> None:
    commit_on(send_clone.repo, {"a.txt": b"a\n"}, "wip")
    assert send_yes() == 0
    assert "Pre-Push-Schutz eingerichtet" in capsys.readouterr().out
    assert guard.MARKER in guard.hook_path(send_clone.repo).read_text(encoding="utf-8")


def test_send_with_a_finding_sends_nothing(send_clone, capsys) -> None:
    repo = send_clone.repo
    old = head(repo, "master")
    commit_on(repo, {"bad.txt": f"Kontakt: {private_address()}\n".encode()}, "wip")
    assert send_yes() == 1
    assert private_address() in capsys.readouterr().err
    assert head(repo, "master") == old == head(send_clone.bare, "master")


def test_send_without_search_terms_needs_the_flag(send_clone, tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setenv("CMD_PS_PUBLISH_CONFIG", str(write_settings(tmp_path / "p.toml", terms=())))
    commit_on(send_clone.repo, {"a.txt": b"a\n"}, "wip")
    expect_usage_error(capsys, SEND, "Add a", "--yes", message="--no-search-terms")
    assert send_yes("Add a", "--no-search-terms") == 0


def test_send_refuses_a_foreign_hook(send_clone, capsys) -> None:
    path = guard.hook_path(send_clone.repo)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    commit_on(send_clone.repo, {"a.txt": b"a\n"}, "wip")
    expect_usage_error(capsys, SEND, "Add a", "--yes", message="pre-push")


# --- preconditions (T019) -------------------------------------------------------

def test_send_needs_a_clean_tree(send_clone, capsys) -> None:
    (send_clone.repo / "README.md").write_bytes(b"geaendert\n")
    expect_usage_error(capsys, SEND, "Add a", "--yes", message="README.md")


def test_send_needs_develop_checked_out(send_clone, capsys) -> None:
    git(send_clone.repo, "switch", "--quiet", "master")
    expect_usage_error(capsys, SEND, "Add a", "--yes", message="develop")


def test_send_needs_develop(git_env, publish_settings, tmp_path, monkeypatch, capsys) -> None:
    clone = make_clone(tmp_path, git_env, {"a.txt": b"a\n"})
    git(clone.repo, "switch", "--quiet", "master")
    git(clone.repo, "branch", "-D", "develop")
    monkeypatch.chdir(clone.repo)
    expect_usage_error(capsys, SEND, "Add a", "--yes", message="develop")


def test_send_needs_master(send_clone, capsys) -> None:
    git(send_clone.repo, "branch", "-D", "master")
    expect_usage_error(capsys, SEND, "Add a", "--yes", message="master")


def test_send_needs_master_merged_into_develop(send_clone, capsys) -> None:
    repo = send_clone.repo
    git(repo, "switch", "--quiet", "master")
    commit_on(repo, {"m.txt": b"m\n"}, "on master")
    git(repo, "switch", "--quiet", "develop")
    expect_usage_error(capsys, SEND, "Add a", "--yes", message="git merge master")


@pytest.mark.parametrize("url", [None, "https://github.com/someone/else.git"])
def test_send_needs_origin_on_the_repository(send_clone, capsys, url) -> None:
    git(send_clone.repo, "remote", "remove", "origin")
    if url:
        git(send_clone.repo, "remote", "add", "origin", url)
    expect_usage_error(capsys, SEND, "Add a", "--yes", message="origin")


def test_send_accepts_origin_without_dot_git(send_clone) -> None:
    git(send_clone.repo, "remote", "set-url", "origin", cli.REPOSITORY_URL)
    commit_on(send_clone.repo, {"a.txt": b"a\n"}, "wip")
    assert send_yes() == 0


def test_send_needs_a_message(send_clone, capsys) -> None:
    expect_usage_error(capsys, SEND, "  \n ", "--yes", message="Nachricht")


def test_send_needs_a_valid_identity(send_clone, capsys) -> None:
    expect_usage_error(capsys, SEND, "Add a", "--yes", "--author", "Your Name <you@example.com>",
                       message="Platzhalter")


# --- sending fails, edge cases (T020, T021) ------------------------------------

def test_send_rejected_by_newer_github_master(send_clone, tmp_path, capsys) -> None:
    repo, bare = send_clone.repo, send_clone.bare
    other = tmp_path / "other"
    git(tmp_path, "clone", "--quiet", str(bare), str(other))
    commit_on(other, {"web.txt": b"im Web geaendert\n"}, "Edit on GitHub")
    git(other, "push", "--quiet", "origin", "master")
    old, develop = head(repo, "master"), None
    commit_on(repo, {"a.txt": b"a\n"}, "wip")
    develop = head(repo, "develop")
    assert send_yes() == cli.EXIT_SEND_FAILED
    assert head(repo, "master") == old and head(repo, "develop") == develop
    assert "zurückgenommen" in capsys.readouterr().err


def test_merge_back_failure_is_reported(send_clone, monkeypatch, capsys) -> None:
    commit_on(send_clone.repo, {"a.txt": b"a\n"}, "wip")
    monkeypatch.setattr(send, "merge_back", lambda repo: False)
    assert send_yes() == cli.EXIT_MERGE_FAILED
    assert "git merge master" in capsys.readouterr().err
    assert len(remote_log(send_clone.bare)) == 2


def test_excluded_files_stay_on_develop(send_clone, capsys) -> None:
    repo = send_clone.repo
    commit_on(repo, {SKIPPED_BACKUP: b"backup\n", "a.txt": b"a\n"}, "wip")
    assert send_yes() == 0
    assert SKIPPED_BACKUP not in git(send_clone.bare, "ls-tree", "-r", "--name-only", "master")
    assert (repo / SKIPPED_BACKUP).exists()
    assert SKIPPED_BACKUP in git(repo, "ls-tree", "-r", "--name-only", "develop")
    assert SKIPPED_BACKUP in capsys.readouterr().out


def test_multi_line_message(send_clone) -> None:
    commit_on(send_clone.repo, {"a.txt": b"a\n"}, "wip")
    assert send_yes("Add a\n\nWith details.") == 0
    assert remote_log(send_clone.bare)[0][3] == "Add a\n\nWith details."


def test_ctrl_c_at_the_question_takes_the_commit_back(send_clone, answer) -> None:
    old = head(send_clone.repo, "master")
    commit_on(send_clone.repo, {"a.txt": b"a\n"}, "wip")
    answer(KeyboardInterrupt())
    assert run(SEND, "Add a") == cli.EXIT_INTERRUPTED
    assert head(send_clone.repo, "master") == old


def test_ctrl_c_while_sending_names_the_state(send_clone, monkeypatch, capsys) -> None:
    commit_on(send_clone.repo, {"a.txt": b"a\n"}, "wip")

    def interrupted(repo):
        raise KeyboardInterrupt
    monkeypatch.setattr(send, "push", interrupted)
    assert send_yes() == cli.EXIT_INTERRUPTED
    assert "git ls-remote origin master" in capsys.readouterr().err


def test_failed_rollback_names_the_commands(send_clone, monkeypatch, capsys) -> None:
    old = head(send_clone.repo, "master")
    commit_on(send_clone.repo, {"a.txt": b"a\n"}, "wip")
    monkeypatch.setattr(send, "push", lambda repo: False)

    def broken(repo, plan, commit):
        raise cli.GitError("kaputt")
    monkeypatch.setattr(send, "rollback", broken)
    assert send_yes() == cli.EXIT_SEND_FAILED
    assert f"git update-ref refs/heads/master {old}" in capsys.readouterr().err


def test_schutz_einrichten(send_clone, capsys) -> None:
    assert run("schutz_einrichten") == 0
    assert "eingerichtet" in capsys.readouterr().out
    assert run("schutz_einrichten") == 0
    assert "aktuell" in capsys.readouterr().out


# --- runtime with the real project content (T029, only on request) -----------

@pytest.mark.skipif(__import__("os").environ.get("CMD_PS_SLOW") != "1", reason="nur mit CMD_PS_SLOW=1 (SC-001)")
def test_sending_the_real_project_takes_less_than_two_minutes(git_env, publish_settings, tmp_path, monkeypatch,
                                                              capsys) -> None:
    import time

    from tools.publish import source
    files = {f.path: f.data for f in source.read_source(REPO) if not f.path.startswith(".claude/skills/projekt")}
    # The hook runs the tool of the clone's working tree; give it the current one (may be uncommitted).
    files.update({f"tools/publish/{p.name}": p.read_bytes() for p in (REPO / "tools" / "publish").glob("*.py")})
    clone = make_clone(tmp_path, git_env, files)
    # The test term of publish_settings is part of the real test files; use one that occurs nowhere.
    settings = write_settings(tmp_path / "slow.toml", terms=(f"Begriff-{__import__('uuid').uuid4().hex}",))
    monkeypatch.setenv("CMD_PS_PUBLISH_CONFIG", str(settings))
    monkeypatch.setenv("PYTHONPATH", str(REPO))
    monkeypatch.chdir(clone.repo)
    commit_on(clone.repo, {"docs/neu.md": b"# Neu\n"}, "wip")
    started = time.monotonic()
    assert send_yes("Add a page") == 0
    seconds = time.monotonic() - started
    print(f"an_GitHub_senden mit {len(files)} Dateien: {seconds:.1f} s", file=sys.stderr)
    assert seconds < 120
