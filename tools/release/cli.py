"""Command line ``python -m tools.release`` (Spec 038, contracts/release-workflow.md).

``version_pruefen TAG`` compares a tag with the version in pyproject.toml,
``notizen VERSION`` prints the release notes, ``bauen`` builds the packages of
the running system and architecture (AppImage and tar.gz, the Windows ZIP or
the macOS DMG), ``pruefsummen FOLDER`` writes SHA256SUMS
over the packages of all architectures (Spec 039), ``bestand_pruefen FOLDER``
checks the inventory of shipped components, ``bildschirmfotos FOLDER`` takes
pictures of the application (Spec 042) and ``qt_hinweise QTSOURCES`` writes
the notices of Qt's third-party components.
Messages are German. Exit codes: 0 success, 1 check failed, 2 usage error.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import TextIO

from tools.publish import versioning
from tools.release import notes

PROJECT_DIR = Path(__file__).resolve().parents[2]
EXIT_OK = 0
EXIT_FAILED = 1
EXIT_USAGE = 2


class ReleaseError(Exception):
    """A check or build step failed; the message is shown to the user (German)."""


def project_version(project: Path = PROJECT_DIR) -> str:
    return versioning.version_from_pyproject((project / "pyproject.toml").read_text(encoding="utf-8"))


def check_tag(tag: str, version: str) -> list[str]:
    """Reasons why ``tag`` does not fit ``version``; empty if it does (FR-008)."""
    reasons = []
    if not versioning.is_valid_version(version):
        reasons.append(f"Version „{version}“ in pyproject.toml hat nicht die Form MAJOR.MINOR.PATCH.")
    if not versioning.is_version_tag(tag):
        reasons.append(f"Tag „{tag}“ hat nicht die Form vMAJOR.MINOR.PATCH.")
    elif tag != versioning.tag_for(version):
        reasons.append(f"Tag {tag} passt nicht zur Version {version} in pyproject.toml "
                       f"(erwartet: {versioning.tag_for(version)}).")
    return reasons


def write_checksums(folder: Path, out: TextIO, err: TextIO) -> int:
    """``pruefsummen``: SHA256SUMS in ``folder`` over every other file (Spec 039 research R6)."""
    from tools.release import build
    files = [path for path in folder.iterdir() if path.is_file() and path.name != build.CHECKSUM_FILE] \
        if folder.is_dir() else []
    if not files:
        print(f"Fehler: In {folder} gibt es keine Dateien für Prüfsummen.", file=err)
        return EXIT_FAILED
    target = build.write_checksums(folder)
    print(f"{target} mit {len(files)} Prüfsummen geschrieben.", file=out)
    return EXIT_OK


def parser() -> argparse.ArgumentParser:
    main = argparse.ArgumentParser(prog="python -m tools.release",
                                   description="Release-Pakete bauen und prüfen (Spec 038).")
    commands = main.add_subparsers(dest="command", required=True)
    check = commands.add_parser("version_pruefen", help="Tag mit der Version in pyproject.toml vergleichen")
    check.add_argument("tag", metavar="TAG")
    text = commands.add_parser("notizen", help="Text des Releases ausgeben")
    text.add_argument("version", metavar="VERSION")
    build = commands.add_parser("bauen",
                                  help="Pakete für das laufende System bauen: AppImage und tar.gz, ZIP oder DMG (dist/release/)")
    build.add_argument("--installieren", action="store_true",
                       help="Bau-Umgebung selbst einrichten (pip install --no-deps); ohne nur prüfen")
    build.add_argument("--probe", action="store_true", help="Probebau: Dateiname mit Zusatz -probe")
    sums = commands.add_parser("pruefsummen", help="SHA256SUMS über alle Dateien eines Ordners schreiben")
    sums.add_argument("folder", metavar="ORDNER", type=Path)
    inventory = commands.add_parser("bestand_pruefen", help="Bestandsliste gegen einen PyInstaller-Ordner oder eine App prüfen")
    inventory.add_argument("folder", metavar="ORDNER", type=Path)
    pictures = commands.add_parser("bildschirmfotos", help="Fotos der Anwendung mit den Testabbildern speichern")
    pictures.add_argument("folder", metavar="ORDNER", type=Path)
    qt = commands.add_parser("qt_hinweise", help="Hinweise der Qt-Drittbestandteile aus den Qt-Quellen erzeugen")
    qt.add_argument("sources", metavar="QTQUELLEN", type=Path, help="Ordner mit den entpackten Qt-Quellen")
    return main


def run(args: argparse.Namespace, out: TextIO, err: TextIO) -> int:
    if args.command == "version_pruefen":
        reasons = check_tag(args.tag, project_version())
        for reason in reasons:
            print(f"Fehler: {reason}", file=err)
        if not reasons:
            print(f"Tag {args.tag} passt zur Version in pyproject.toml.", file=out)
        return EXIT_FAILED if reasons else EXIT_OK
    if args.command == "notizen":
        out.write(notes.release_notes(args.version))
        return EXIT_OK
    if args.command == "bauen":
        from tools.release import build
        build.build(PROJECT_DIR, install=args.installieren, probe=args.probe, out=out)
        return EXIT_OK
    if args.command == "pruefsummen":
        return write_checksums(args.folder, out, err)
    if args.command == "bestand_pruefen":
        from tools.release import inventory
        return inventory.run_check(args.folder, PROJECT_DIR, out, err)
    if args.command == "bildschirmfotos":
        from tools.release import screenshots
        screenshots.take_all(PROJECT_DIR, args.folder, out)
        return EXIT_OK
    from tools.release import qt_notices
    qt_notices.write_notices(args.sources, PROJECT_DIR, out)
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        return run(args, sys.stdout, sys.stderr)
    except (ReleaseError, ValueError, OSError) as error:
        print(f"Fehler: {error}", file=sys.stderr)
        return EXIT_FAILED
    except KeyboardInterrupt:
        print("Abgebrochen.", file=sys.stderr)
        return 130
