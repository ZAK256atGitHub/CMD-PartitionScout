"""Exclusions, finding kinds, scan and allow list of the publishing tool (Spec 033).

T005, T016–T018, T027, T028. Values that would be findings are assembled at run
time (publish_helpers), so this file itself stays free of findings.
"""

from __future__ import annotations

import ast
import getpass
import os
import re
import sys
from pathlib import Path

import pytest

from publish_helpers import FAKE_USER, github_token, home_path, pem_header, private_address, xz_bytes
from tools.publish import rules, scan, source
from tools.publish.scan import InPath, Line, Offset
from tools.publish.settings import AllowEntry

REPO = Path(__file__).resolve().parent.parent
USERS = (FAKE_USER,)


def sf(path: str, data: bytes, mode: str = "100644") -> source.SourceFile:
    return source.SourceFile(path=path, mode=mode, blob="0" * 40, data=data)


def run(files, terms=(), allow=(), users=USERS) -> scan.ScanReport:
    return scan.scan(files, users, terms, allow)


def kinds(report: scan.ScanReport) -> list[str]:
    return [f.kind for f in report.findings]


# --- exclusions (T005) ------------------------------------------------------

def test_exclusions_drop_the_backup_skill_with_reason() -> None:
    files = [sf(".claude/skills/projekt-sicherung/SKILL.md", b""),
             sf(".claude/skills/projekt-sicherung/scripts/sicherung.py", b""),
             sf(".claude/skills/speckit-plan/SKILL.md", b""), sf("README.md", b"")]
    kept, skipped, stale = rules.apply_exclusions(files)
    assert [f.path for f in kept] == [".claude/skills/speckit-plan/SKILL.md", "README.md"]
    assert [f.path for f, _ in skipped] == [".claude/skills/projekt-sicherung/SKILL.md",
                                             ".claude/skills/projekt-sicherung/scripts/sicherung.py"]
    assert all(e.path == ".claude/skills/projekt-sicherung/" for _, e in skipped)
    assert stale == []


def test_folder_and_file_entries_and_stale_entries() -> None:
    exclusions = (rules.Exclusion("docs/", "folder"), rules.Exclusion("a.txt", "file"),
                  rules.Exclusion("gone/", "stale"))
    files = [sf("docs/x.md", b""), sf("docsx/y.md", b""), sf("a.txt", b""), sf("a.txt.bak", b"")]
    kept, skipped, stale = rules.apply_exclusions(files, exclusions)
    assert [f.path for f in kept] == ["docsx/y.md", "a.txt.bak"]
    assert [f.path for f, _ in skipped] == ["docs/x.md", "a.txt"]
    assert [e.path for e in stale] == ["gone/"]


def test_exclusion_list_is_the_only_one_and_every_entry_has_a_reason() -> None:
    assert rules.EXCLUSIONS
    assert all(e.reason.strip() for e in rules.EXCLUSIONS)
    assert any(e.path == ".claude/skills/projekt-sicherung/" for e in rules.EXCLUSIONS)
    pattern = re.compile(r"^EXCLUSIONS\b[^=\n]*=", re.MULTILINE)
    defined = [p for p in (REPO / "tools" / "publish").glob("*.py") if pattern.search(p.read_text("utf-8"))]
    assert [p.name for p in defined] == ["rules.py"]


# --- finding kinds (T016) ---------------------------------------------------

@pytest.mark.parametrize("text", [
    home_path() + "/datei.txt",
    "/" + "Users/" + FAKE_USER + "/Desktop",
    "C:" + "\\" + "Users" + "\\" + FAKE_USER + "\\Documents",
    "c:" + "/users/" + FAKE_USER.upper() + "/x",
    "C:" + "\\\\" + "Users" + "\\\\" + FAKE_USER,
])
def test_home_paths_with_the_user_name_are_found(text) -> None:
    report = run([sf("a.md", text.encode())])
    assert kinds(report) == ["home-pfad"]


@pytest.mark.parametrize("text", ["/home/", "/home/anderer/x", "cd /home && ls", "/home/" + FAKE_USER + "xyz"])
def test_other_home_paths_are_no_findings(text) -> None:
    assert kinds(run([sf("a.md", text.encode())])) == []


def test_user_name_only_as_a_whole_word_and_ignoring_case() -> None:
    assert kinds(run([sf("a.md", b"von " + FAKE_USER.upper().encode() + b" erstellt")])) == ["benutzername"]
    assert kinds(run([sf("a.md", b"x" + FAKE_USER.encode() + b"y und " + FAKE_USER.encode() + b"_2")])) == []


def test_private_addresses_are_found_and_allowed_ones_not() -> None:
    allowed = ["noreply" + "@anthropic.com", "123+abc" + "@users.noreply.github.com",
               "you" + "@example.com", "a" + "@example.org", "b" + "@example.net"]
    text = " ".join([private_address(), *allowed]).encode()
    report = run([sf("a.md", text)])
    assert kinds(report) == ["email"]
    assert report.findings[0].value == private_address()
    assert report.findings[0].shown == private_address()


@pytest.mark.parametrize("secret", [
    pem_header(),
    github_token(),
    "github" + "_pat_" + "A" * 30,
    "AK" + "IA" + "ABCDEFGHIJKLMNOP",
    "sk-" + "ant-" + "x" * 30,
    "xo" + "xb-" + "1234567890-abc",
])
def test_keys_and_tokens_are_found_and_masked(secret) -> None:
    report = run([sf("a.txt", b"key = " + secret.encode() + b"\n")])
    assert kinds(report) == ["schluessel"]
    finding = report.findings[0]
    assert finding.shown == finding.value[:4] + "…"
    assert secret not in finding.shown


def test_short_lookalikes_are_no_keys() -> None:
    text = ("gh" + "p_short AK" + "IA123 -----BEGIN PUBLIC KEY-----").encode()
    assert kinds(run([sf("a.txt", text)])) == []


def test_search_terms_in_utf8_and_latin1_ignoring_case_and_never_shown() -> None:
    term = "Jürgen Prüfer"
    files = [sf("a.md", "Autor: JÜRGEN PRÜFER\n".encode()),
             sf("b.bin", b"\x00" + term.encode("latin-1") + b"\x00"),
             sf("c.md", "jürgen prüfer".encode())]
    report = run(files, terms=("Muster", term))
    assert kinds(report) == ["suchbegriff"] * 3
    assert {f.shown for f in report.findings} == {"Suchbegriff Nr. 2"}
    for finding in report.findings:
        assert "rgen" not in finding.shown


# --- scan (T017) ------------------------------------------------------------

def test_locations_line_offset_packed_and_path() -> None:
    text = b"erste Zeile\nzweite\n" + private_address().encode() + b"\n"
    binary = b"\x00\x01" + private_address().encode()
    packed = b"\x00" * 100 + private_address().encode()
    files = [sf("docs/a.md", text), sf("bin/b.dat", binary), sf("img/c.dhd.xz", xz_bytes(packed)),
             sf(f"pfad/{FAKE_USER}/d.txt", b"ok")]
    report = run(files)
    where = {(f.path, f.where, f.packed) for f in report.findings}
    assert where == {
        ("docs/a.md", Line(3), False),
        ("bin/b.dat", Offset(2), False),
        ("img/c.dhd.xz", Offset(100), True),
        (f"pfad/{FAKE_USER}/d.txt", InPath(), False),
    }


def test_broken_xz_is_not_checkable_and_cannot_be_allowed() -> None:
    files = [sf("img/x.dhd.xz", b"\xfd7zXZ\x00kaputt")]
    allow = (AllowEntry("*", ("*",), "everything"),)
    report = run(files, allow=allow)
    assert kinds(report) == ["nicht-pruefbar"]
    assert report.findings[0].path == "img/x.dhd.xz"


def test_all_findings_are_collected_and_sorted() -> None:
    files = [sf("z.md", (private_address() + "\n" + github_token()).encode()),
             sf("a.md", b"\n\n" + home_path().encode())]
    report = run(files)
    assert [(f.path, f.where) for f in report.findings] == [("a.md", Line(3)), ("z.md", Line(1)), ("z.md", Line(2))]
    assert report.files == 2
    assert report.bytes_scanned == sum(len(f.data) for f in files)


def test_home_path_is_not_reported_twice_as_user_name() -> None:
    assert kinds(run([sf("a.md", home_path().encode())])) == ["home-pfad"]


def test_terms_checked_flag() -> None:
    assert run([sf("a", b"")]).terms_checked is False
    assert run([sf("a", b"")], terms=("x",)).terms_checked is True


# --- allow list (T018) ------------------------------------------------------

def test_allow_entry_applies_only_in_its_files() -> None:
    address = private_address()
    files = [sf("docs/ok.md", address.encode()), sf("docs/other.md", address.encode())]
    allow = (AllowEntry(address.upper(), ("docs/ok.md",), "public", personal=True),)
    report = run(files, allow=allow)
    assert [(f.path, f.kind) for f in report.findings] == [("docs/other.md", "email")]
    assert report.allowed == 1
    assert report.stale_allow == ()


def test_allow_everywhere_and_stale_entries() -> None:
    files = [sf("a.md", github_token().encode()), sf("b.md", github_token().encode())]
    everywhere = AllowEntry(github_token(), ("*",), "test", personal=False)
    stale = AllowEntry("nie da", ("a.md",), "stale", personal=True)
    report = run(files, allow=(everywhere, stale))
    assert report.findings == ()
    assert report.allowed == 2
    assert report.stale_allow == (stale,)


def test_generic_allow_list_entries_have_reasons() -> None:
    assert all(entry.reason.strip() and not entry.personal and entry.files for entry in rules.ALLOW)


# --- standard library only (T027) -------------------------------------------

def test_tool_imports_only_the_standard_library() -> None:
    """FR-020: no extra package, nothing from src/ or tools/vice_testdata/."""
    foreign = {}
    for path in sorted((REPO / "tools" / "publish").glob("*.py")):
        tree = ast.parse(path.read_text("utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            for name in names:
                top = name.split(".")[0]
                if top in sys.stdlib_module_names or name == "__future__" or name.startswith("tools.publish"):
                    continue
                foreign.setdefault(path.name, set()).add(name)
    assert not foreign, f"Importe außerhalb der Standardbibliothek: {foreign}"


# --- the real project (T028, SC-004) ----------------------------------------

def test_checked_in_project_has_no_findings_without_packed_images() -> None:
    """Generic rules and the real user name; .xz files are left out (research R11).

    On GitHub Actions the user is "runner", a plain word that is not private
    and occurs in the docs; there only the generic rules apply (Spec 035).
    """
    on_ci = os.environ.get("GITHUB_ACTIONS") == "true"
    users = () if on_ci else tuple({getpass.getuser(), Path.home().name})
    kept, _, _ = rules.apply_exclusions(source.read_source(REPO))
    report = scan.scan([f for f in kept if not f.path.endswith(".xz")], users, (), rules.ALLOW)
    assert report.findings == (), "\n".join(f"{f.path} {f.where} {f.kind}" for f in report.findings)


# --- third-party license texts of the release packages (Spec 038) -------------

def test_addresses_in_third_party_license_texts_are_allowed() -> None:
    text = f"Copyright 2020 Jemand <{private_address()}>\n".encode()
    report = scan.scan([sf("packaging/licenses/zlib.txt", text)], [FAKE_USER], [], ())
    assert report.findings == () and report.allowed == 1


@pytest.mark.parametrize("path", ["packaging/licenses/inventory.json", "packaging/other.txt", "README.md",
                                  "src/cmd_partitionscout/licenses/MIT.txt"])
def test_addresses_elsewhere_are_still_findings(path) -> None:
    report = scan.scan([sf(path, f"Kontakt: {private_address()}\n".encode())], [FAKE_USER], [], ())
    assert kinds(report) == [rules.EMAIL]


def test_user_names_in_third_party_license_texts_are_allowed() -> None:
    # An author's first name can equal the local login name.
    text = f"Copyright (C) 2001 {FAKE_USER.capitalize()} Jansen\n".encode()
    report = scan.scan([sf("packaging/licenses/xz.txt", text)], [FAKE_USER], [], ())
    assert report.findings == () and report.allowed == 1


def test_user_names_elsewhere_are_still_findings() -> None:
    text = f"Copyright (C) 2001 {FAKE_USER.capitalize()} Jansen\n".encode()
    report = scan.scan([sf("packaging/licenses/inventory.json", text)], [FAKE_USER], [], ())
    assert kinds(report) == [rules.USER_NAME]


def test_other_kinds_in_license_texts_are_still_findings() -> None:
    text = f"build in {home_path()} with {github_token()}\n".encode()
    report = scan.scan([sf("packaging/licenses/x.txt", text)], [FAKE_USER], [], ())
    assert sorted(kinds(report)) == sorted([rules.HOME_PATH, rules.KEY])
