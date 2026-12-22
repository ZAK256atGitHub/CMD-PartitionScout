"""Command line ``python -m tools.publish`` (Specs 033 and 034, contracts/publish-command.md).

``check`` scans the files of HEAD for private data. ``build TARGET`` checks
the preconditions, scans and then writes the new repository; it never pushes.
``an_GitHub_senden MESSAGE`` (Spec 034) puts the state of ``develop`` as one
commit on ``master`` and pushes ``master`` only; ``schutz_einrichten``
installs the pre-push guard and the hidden ``pre_push_pruefen`` is what the
guard calls. ``release_erstellen`` (Spec 038) tags the sent ``master`` with
``v<version>`` and pushes only that tag; the release workflow builds from it.
Exit codes: 0 success, 1 findings, 2 preconditions or usage errors, 3 sending
failed (commit or tag taken back), 4 sent but the merge back into develop
failed, 130 Ctrl+C.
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

from tools.publish import build, guard, release, rules, scan, send, source
from tools.publish.errors import GitError, UsageError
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
EXIT_SEND_FAILED = 3
EXIT_MERGE_FAILED = 4
EXIT_INTERRUPTED = 130

# Same address as REPOSITORY_URL of the application (test_repository_url_is_the_same_everywhere).
REPOSITORY_URL = "https://github.com/ZAK256atGitHub/CMD-PartitionScout"
DEFAULT_MESSAGE = "Initial public release"
BRANCH = "master"


def parser() -> argparse.ArgumentParser:
    main = argparse.ArgumentParser(
        prog="python -m tools.publish",
        description="Veröffentlichen (Specs 033, 034): prüft den eingecheckten Stand auf private Daten, "
                    "erzeugt ein neues Repo mit genau einem Commit (build, pusht nie) oder sendet den Stand "
                    "von develop als einen Commit auf master an GitHub (an_GitHub_senden).",
    )
    commands = main.add_subparsers(dest="command", required=True,
                                   metavar="{check,build,an_GitHub_senden,release_erstellen,schutz_einrichten}")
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
    sender = commands.add_parser("an_GitHub_senden",
                                 help="Stand von develop als einen Commit auf master legen und master senden")
    sender.add_argument("message", metavar="NACHRICHT", help="Commit-Nachricht (englisch)")
    sender.add_argument("--author", help="Git-Identität „Name <E-Mail>“, nur No-Reply-Adresse von GitHub")
    sender.add_argument("--config", help="Einstellungsdatei, wie bei check")
    sender.add_argument("--no-search-terms", action="store_true",
                        help="ausdrücklich ohne persönliche Suchbegriffe senden")
    sender.add_argument("--yes", action="store_true", help="ohne Rückfrage senden")
    releaser = commands.add_parser("release_erstellen",
                                   help="Versions-Tag auf den gesendeten master setzen und senden (Release)")
    releaser.add_argument("--config", help="Einstellungsdatei, wie bei check (No-Reply-Identität für den Tag)")
    releaser.add_argument("--yes", action="store_true", help="ohne Rückfrage")
    commands.add_parser("schutz_einrichten", help="Pre-Push-Schutz im Klon einrichten")
    # Called by the hook only; without help it does not appear in the overview.
    hook = commands.add_parser("pre_push_pruefen")
    hook.add_argument("remote", nargs="?")
    hook.add_argument("url", nargs="?")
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


def _confirmed(prompt: str = "Senden? [j/N] ") -> bool:
    try:
        reply = input(prompt)
    except EOFError:
        print()
        return False
    return reply.strip().lower() in ("j", "ja")


def _guard(repo: Path, out: TextIO) -> None:
    if guard.install(repo):
        print(f"Pre-Push-Schutz eingerichtet: {guard.hook_path(repo)}", file=out)


def _take_back(repo: Path, plan: send.SendPlan, commit: str, err: TextIO) -> bool:
    try:
        send.rollback(repo, plan, commit)
    except GitError as error:
        print(f"Fehler: Zurücknehmen fehlgeschlagen ({error}). Von Hand wiederherstellen:\n"
              f"  git update-ref refs/heads/master {plan.old_master}", file=err)
        return False
    return True


def run_send(args: argparse.Namespace, out: TextIO, err: TextIO) -> int:
    """an_GitHub_senden (Spec 034, data-model.md „Ablauf“)."""
    repo = source.project_root(Path.cwd())
    settings = _settings(args.config)
    identity = send.check_send_preconditions(repo, settings, args.author, args.message, args.no_search_terms,
                                             REPOSITORY_URL)
    _guard(repo, out)
    kept, skipped, stale = rules.apply_exclusions(source.read_source(repo, send.DEVELOP_REF))
    now = datetime.now(timezone.utc).replace(microsecond=0)
    plan = send.make_plan(repo, [file.path for file, _ in skipped], args.message, identity, now)
    if plan.is_empty:
        print("Nichts Neues: develop enthält gegenüber master keine Änderung; nichts gesendet.", file=out)
        return EXIT_OK
    report = scan.scan(kept, local_users(), settings.terms, rules.ALLOW + settings.allow)
    _print_hints(stale, report, out)
    if report.findings:
        _print_findings(report, err)
        print("Nichts gesendet; master ist unverändert. Funde beheben oder freigeben.", file=err)
        return EXIT_FINDINGS
    print(f"Prüfung auf private Daten: 0 Funde in {report.files} Dateien ({report.allowed} freigegeben, "
          f"{_size(report.bytes_scanned)} durchsucht).", file=out)
    title = plan.message.splitlines()[0]
    print(f"Zu senden nach {REPOSITORY_URL} (master):", file=out)
    print(f"  Nachricht:      {title}", file=out)
    print(f"  Identität:      {identity}", file=out)
    print(f"  Zeit:           {now:%Y-%m-%d %H:%M:%S} +0000", file=out)
    print(f"  Änderungen:     {len(plan.added)} neu, {len(plan.modified)} geändert, "
          f"{len(plan.deleted)} gelöscht", file=out)
    for file, entry in skipped:
        print(f"  Ausgelassen:    {file.path} – {entry.reason}", file=out)
    commit = send.commit_squash(repo, plan)
    try:
        if not args.yes and not _confirmed():
            _take_back(repo, plan, commit, err)
            print("Nicht gesendet; master ist unverändert.", file=out)
            return EXIT_OK
    except KeyboardInterrupt:
        _take_back(repo, plan, commit, err)
        raise
    try:
        sent = send.push(repo)
    except KeyboardInterrupt:
        print(f"Abgebrochen während des Sendens. master lokal: {commit[:7]} (vorher {plan.old_master[:7]}). "
              "Ob er auf GitHub angekommen ist, zeigt: git ls-remote origin master", file=err)
        return EXIT_INTERRUPTED
    if not sent:
        if _take_back(repo, plan, commit, err):
            print("Senden fehlgeschlagen (Meldung von git oben); der Commit auf master wurde zurückgenommen, "
                  "develop ist unverändert.", file=err)
        return EXIT_SEND_FAILED
    print(f"Gesendet: master {plan.old_master[:7]} → {commit[:7]} „{title}“", file=out)
    if not send.merge_back(repo):
        print("Fehler: master konnte nicht in develop übernommen werden. Der Stand ist gesendet; "
              "bitte von Hand übernehmen: git merge master", file=err)
        return EXIT_MERGE_FAILED
    print("master in develop übernommen; ausgecheckt: develop.", file=out)
    return EXIT_OK


def run_release(args: argparse.Namespace, out: TextIO, err: TextIO) -> int:
    """release_erstellen (Spec 038, contracts/release-command.md)."""
    repo = source.project_root(Path.cwd())
    settings = _settings(args.config)
    _guard(repo, out)
    plan = release.check_release_preconditions(repo, settings, REPOSITORY_URL)
    print(f"Release erstellen für {REPOSITORY_URL}:", file=out)
    print(f"  Version:   {plan.version}", file=out)
    print(f"  Tag:       {plan.tag} (kommentiert)", file=out)
    print(f"  Commit:    {plan.commit[:7]} {plan.subject}", file=out)
    print(f"  Tagger:    {plan.identity}", file=out)
    if not args.yes and not _confirmed(f"Release {plan.tag} erstellen? [j/N] "):
        print("Kein Release erstellt; kein Tag angelegt.", file=out)
        return EXIT_OK
    release.create_tag(repo, plan)
    try:
        sent = release.push_tag(repo, plan.tag)
    except KeyboardInterrupt:
        release.delete_tag(repo, plan.tag)
        print(f"Abgebrochen; der lokale Tag {plan.tag} wurde entfernt. Ob er auf GitHub angekommen ist, zeigt: "
              f"git ls-remote --tags origin {plan.tag}", file=err)
        return EXIT_INTERRUPTED
    if not sent:
        release.delete_tag(repo, plan.tag)
        print(f"Senden fehlgeschlagen (Meldung von git oben); der lokale Tag {plan.tag} wurde entfernt.", file=err)
        return EXIT_SEND_FAILED
    print(f"Tag {plan.tag} gesendet. GitHub baut jetzt das Release:", file=out)
    print(f"  {REPOSITORY_URL}/actions", file=out)
    print(f"Fertig ist es unter {REPOSITORY_URL}/releases/tag/{plan.tag}", file=out)
    return EXIT_OK


def run_guard(out: TextIO) -> int:
    repo = source.project_root(Path.cwd())
    if guard.install(repo):
        print(f"Pre-Push-Schutz eingerichtet: {guard.hook_path(repo)}", file=out)
    else:
        print(f"Pre-Push-Schutz ist schon eingerichtet und aktuell: {guard.hook_path(repo)}", file=out)
    return EXIT_OK


def run_pre_push(stdin: TextIO, err: TextIO) -> int:
    """Called by the hook: refuse everything but checked fast-forwards of master (FR-011)."""
    repo = source.project_root(Path.cwd())
    updates = guard.parse_updates(stdin.read())
    reasons = guard.check_updates(repo, updates)
    if reasons:
        for reason in reasons:
            print(reason, file=err)
        return EXIT_FINDINGS
    settings = _settings(None)
    for update in updates:
        kept, _, _ = rules.apply_exclusions(source.read_source(repo, update.local_sha))
        report = scan.scan(kept, local_users(), settings.terms, rules.ALLOW + settings.allow)
        if not report.terms_checked:
            print("Hinweis: persönliche Suchbegriffe wurden nicht geprüft (keine in der Einstellungsdatei).",
                  file=err)
        if report.findings:
            _print_findings(report, err)
            print(f"Push abgelehnt: {len(report.findings)} Fund(e) bei der Prüfung auf private Daten.", file=err)
            return EXIT_FINDINGS
        if guard.is_tag_update(update):
            commit = source.rev_parse(repo, update.local_sha) or update.local_sha
            print(f"Pre-Push-Schutz: Tag {guard.tag_name(update)} ({commit[:7]}) geprüft, 0 Funde.", file=err)
        else:
            print(f"Pre-Push-Schutz: master {update.local_sha[:7]} geprüft, 0 Funde.", file=err)
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    args = parser().parse_args(argv)
    out, err = sys.stdout, sys.stderr
    try:
        if args.command == "check":
            return run_check(args, out, err)
        if args.command == "an_GitHub_senden":
            return run_send(args, out, err)
        if args.command == "release_erstellen":
            return run_release(args, out, err)
        if args.command == "schutz_einrichten":
            return run_guard(out)
        if args.command == "pre_push_pruefen":
            return run_pre_push(sys.stdin, err)
        return run_build(args, out, err)
    except UsageError as error:
        print(f"Fehler: {error}", file=err)
        return EXIT_USAGE
    except KeyboardInterrupt:
        print("Abgebrochen.", file=err)
        return EXIT_INTERRUPTED
