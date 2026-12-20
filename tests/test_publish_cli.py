"""Command line of the publishing tool (Spec 033, T012, T019, T023, T024)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from publish_helpers import (
    TEST_AUTHOR,
    TEST_EMAIL,
    TEST_TERM,
    git,
    make_repo,
    private_address,
    snapshot_repo,
    write_settings,
    xz_bytes,
)
from tools.publish import cli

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
                            capture_output=True, text=True, check=False)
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
    (project / "README.md").write_text(private_address())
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
    (project / "README.md").write_text("changed\n")
    (project / "src" / "app.py").write_text("staged\n")
    git(project, "add", "src/app.py")
    (project / "neu.txt").write_text("new\n")
    (project / "egal.log").write_text("ignored\n")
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
        (target / "x").write_text("x")
    else:
        target = tmp_path / "file"
        target.write_text("x")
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
    assert "andere" not in (project / ".git" / "config").read_text()
    assert "andere" not in git_env.read_text()


def test_identity_from_settings(project, publish_settings, tmp_path) -> None:
    target = tmp_path / "public"
    assert run("build", str(target)) == 0
    assert git(target, "log", "-1", "--format=%ae").strip() == TEST_EMAIL
