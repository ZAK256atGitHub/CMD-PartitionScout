"""Command line ``python -m tools.publish`` (Spec 033, contracts/publish-command.md).

``check`` scans the files of HEAD for private data. ``build TARGET`` checks
the preconditions, scans and then writes the new repository. The tool never
pushes and never adds a remote. Exit codes (research R9): 0 success, 1 findings,
2 preconditions or usage errors, 130 Ctrl+C.
"""

from __future__ import annotations

import argparse
import getpass
import os
import shlex
import sys
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import TextIO

from tools.publish import build, rules, scan, source
from tools.publish.errors import UsageError
from tools.publish.settings import (
    Identity,
    Settings,
    config_path,
    load_settings,
    parse_identity,
    validate_identity,
)

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_USAGE = 2
EXIT_INTERRUPTED = 130

# Same address as REPOSITORY_URL of the application (test_repository_url_is_the_same_everywhere).
REPOSITORY_URL = "https://github.com/ZAK256atGitHub/CMD-PartitionScout"
DEFAULT_MESSAGE = "Initial public release"
BRANCH = "master"


def parser() -> argparse.ArgumentParser:
    main = argparse.ArgumentParser(
        prog="python -m tools.publish",
        description="Veröffentlichen mit frischer Historie (Spec 033): prüft den eingecheckten Stand auf "
                    "private Daten und erzeugt daraus ein neues Repo mit genau einem Commit. Pusht nie.",
    )
    commands = main.add_subparsers(dest="command", required=True, metavar="{check,build}")
    check = commands.add_parser("check", help="nur prüfen, nichts anlegen")
    check.add_argument("--config", help="Einstellungsdatei (Vorgabe: $CMD_PS_PUBLISH_CONFIG oder "
                                        "~/.config/cmd-partitionscout/publish.toml)")
    make = commands.add_parser("build", help="neues Repo mit einem Commit erzeugen")
    make.add_argument("target", metavar="ZIELORDNER", help="außerhalb des Projekts, nicht vorhanden oder leer")
    make.add_argument("--author", help="Git-Identität „Name <E-Mail>“, nur No-Reply-Adresse von GitHub")
    make.add_argument("--message", default=DEFAULT_MESSAGE, help=f"Commit-Nachricht (Vorgabe: „{DEFAULT_MESSAGE}“)")
    make.add_argument("--config", help="Einstellungsdatei, wie bei check")
    make.add_argument("--no-search-terms", action="store_true",
                      help="ausdrücklich ohne persönliche Suchbegriffe erzeugen")
    return main


def local_users() -> tuple[str, ...]:
    """Local user name, plus the name of the home folder if it differs (research R5)."""
    names = {getpass.getuser(), Path.home().name}
    return tuple(sorted(name for name in names if name))


def _size(count: int) -> str:
    return f"{count / 2**20:.1f} MiB".replace(".", ",")


def _print_findings(report: scan.ScanReport, err: TextIO) -> None:
    print(f"Prüfung auf private Daten: {len(report.findings)} Funde in {report.files} Dateien "
          f"({report.allowed} freigegeben)", file=err)
    for finding in report.findings:
        place = f"{finding.path}{finding.where}" + (" (entpackt)" if finding.packed else "")
        print(f"  {place:<40} {finding.kind:<15} {finding.shown}", file=err)


def _print_hints(stale_exclusions: Sequence[rules.Exclusion], report: scan.ScanReport, out: TextIO) -> None:
    for entry in stale_exclusions:
        print(f"Hinweis: Ausnahme {entry.path} trifft keine Datei mehr (Liste in tools/publish/rules.py).", file=out)
    for allow in report.stale_allow:
        where = "Einstellungsdatei" if allow.personal else "tools/publish/rules.py"
        print(f"Hinweis: Freigabe für {', '.join(allow.files)} gibt nichts frei ({where}).", file=out)
    if not report.terms_checked:
        print("Hinweis: persönliche Suchbegriffe wurden nicht geprüft (keine in der Einstellungsdatei).", file=out)


def _settings(argument: str | None) -> Settings:
    path, explicit = config_path(argument, os.environ)
    return load_settings(path, explicit)


def _scan(project: Path, settings: Settings) -> tuple[
    list[source.SourceFile], list[tuple[source.SourceFile, rules.Exclusion]], list[rules.Exclusion], scan.ScanReport,
]:
    files = source.read_source(project)
    kept, skipped, stale = rules.apply_exclusions(files)
    report = scan.scan(kept, local_users(), settings.terms, rules.ALLOW + settings.allow)
    return kept, skipped, stale, report


def run_check(args: argparse.Namespace, out: TextIO, err: TextIO) -> int:
    project = source.project_root(Path.cwd())
    settings = _settings(args.config)
    if source.current_branch(project) != BRANCH or source.dirty_paths(project):
        print("Hinweis: geprüft wird der Stand von HEAD, nicht der Arbeitsbaum "
              "(Arbeitsbaum nicht sauber oder Branch nicht master).", file=out)
    _, _, stale, report = _scan(project, settings)
    _print_hints(stale, report, out)
    if report.findings:
        _print_findings(report, err)
        return EXIT_FINDINGS
    print(f"Prüfung auf private Daten: 0 Funde in {report.files} Dateien ({report.allowed} freigegeben, "
          f"{_size(report.bytes_scanned)} durchsucht).", file=out)
    return EXIT_OK


def check_preconditions(project: Path, target: Path, settings: Settings, author: str | None,
                        without_terms: bool = False) -> Identity:
    """Order of contracts/publish-command.md; each failure is a usage error (FR-014–FR-017)."""
    branch = source.current_branch(project)
    if branch != BRANCH:
        raise UsageError(f"Branch „{branch or 'kein Branch (HEAD losgelöst)'}“ ist ausgecheckt; "
                         f"veröffentlicht wird nur „{BRANCH}“.")
    dirty = source.dirty_paths(project)
    if dirty:
        raise UsageError("Der Arbeitsbaum ist nicht sauber; erst committen oder aufräumen:\n  " + "\n  ".join(dirty))
    if not settings.terms and not without_terms:
        where = settings.source or config_path(None, {})[0]
        raise UsageError(f"Keine persönlichen Suchbegriffe (Klarname, Anschrift) gefunden. Ohne sie wird kein Repo "
                         f"erzeugt. Einstellungsdatei: {where}, Abschnitt [search] terms = [...]; "
                         f"oder ausdrücklich ohne: --no-search-terms.")
    if author:
        identity = parse_identity(author)
    elif settings.identity:
        identity = settings.identity
    else:
        raise UsageError("Keine Git-Identität angegeben: --author „Name <E-Mail>“ oder [identity] in der "
                         "Einstellungsdatei. Die Git-Konfiguration wird bewusst nicht verwendet.")
    validate_identity(identity)
    build.check_target(target, project)
    return identity


def shell_path(path: Path) -> str:
    """The path quoted so that the printed cd command can be copied into a shell."""
    text = str(path)
    if os.name == "nt":
        return f'"{text}"' if " " in text else text
    return shlex.quote(text)


def run_build(args: argparse.Namespace, out: TextIO, err: TextIO) -> int:
    project = source.project_root(Path.cwd())
    settings = _settings(args.config)
    # normpath removes ".." without following symlinks, so the printed path stays the one given.
    target = Path(os.path.normpath(Path(args.target).expanduser().absolute()))
    identity = check_preconditions(project, target, settings, args.author, args.no_search_terms)
    source_commit = source.head_commit(project)
    kept, skipped, stale, report = _scan(project, settings)
    _print_hints(stale, report, out)
    if report.findings:
        _print_findings(report, err)
        print("Kein Repo erzeugt. Funde beheben oder in der Erlaubnisliste freigeben.", file=err)
        return EXIT_FINDINGS
    now = datetime.now(timezone.utc).replace(microsecond=0)
    commit = build.build_into(target, kept, identity, args.message, now)
    total = sum(len(file.data) for file in kept)
    print(f"Neues Repo erzeugt: {target}", file=out)
    print(f"  Dateien:        {len(kept)} ({_size(total)})", file=out)
    print(f"  Ausgelassen:    {len(skipped)} Datei(en)", file=out)
    for file, entry in skipped:
        print(f"    {file.path} – {entry.reason}", file=out)
    print(f"  Commit:         {commit} „{args.message}“", file=out)
    print(f"  Identität:      {identity}", file=out)
    print(f"  Zeit:           {now:%Y-%m-%d %H:%M:%S} +0000", file=out)
    print(f"  Ausgangsstand:  {source_commit} ({BRANCH}, wird nicht veröffentlicht)", file=out)
    terms = str(len(settings.terms)) if settings.terms else "keine (--no-search-terms)"
    print(f"  Prüfung:        0 Funde, {report.allowed} freigegeben, "
          f"persönliche Suchbegriffe: {terms}", file=out)
    print("Nächste Schritte von Hand (macht das Werkzeug nicht):", file=out)
    print(f"  cd {shell_path(target)}", file=out)
    print(f"  git remote add origin {REPOSITORY_URL}.git", file=out)
    print(f"  git push -u origin {BRANCH}", file=out)
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    args = parser().parse_args(argv)
    out, err = sys.stdout, sys.stderr
    try:
        if args.command == "check":
            return run_check(args, out, err)
        return run_build(args, out, err)
    except UsageError as error:
        print(f"Fehler: {error}", file=err)
        return EXIT_USAGE
    except KeyboardInterrupt:
        print("Abgebrochen.", file=err)
        return EXIT_INTERRUPTED
