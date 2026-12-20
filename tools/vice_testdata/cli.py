"""Command line ``python -m tools.vice_testdata`` (Spec 021, contracts/cli.md)."""

from __future__ import annotations

import argparse
import datetime
import logging
import sys
from pathlib import Path

EXIT_OK, EXIT_FAILED, EXIT_USAGE, EXIT_INTERRUPTED = 0, 1, 2, 130


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m tools.vice_testdata",
        description="Testdaten-Generator: echte CMD-HD-Abbilder mit VICE erzeugen und scrubben (Spec 021).",
    )
    commands = parser.add_subparsers(dest="command", metavar="BEFEHL")

    build = commands.add_parser("build", help="Szenarien mit VICE erzeugen und unter test_data/real/ ablegen")
    build.add_argument("names", nargs="*", metavar="SZENARIO", help="Name(n) aus tools/vice_testdata/scenarios/")
    build.add_argument("--all", action="store_true", help="alle Szenarien erzeugen")
    build.add_argument("--list", action="store_true", help="vorhandene Szenarien auflisten")
    build.add_argument("--diag", type=Path, help="Diagnoseordner (Vorgabe: <workdir>/diag/<zeit>-<szenario>/)")

    scrub = commands.add_parser("scrub", help="Community-Abbild samt LUN-Dateien scrubben")
    scrub.add_argument("source", type=Path, metavar="QUELLE.dhd")
    scrub.add_argument("target", type=Path, metavar="ZIELORDNER")
    scrub.add_argument("--xz", action="store_true", help="zusätzlich .xz-Dateien anlegen")
    scrub.add_argument("--force", action="store_true", help="vorhandene Dateien im Zielordner überschreiben")
    return parser


def _error(message: str) -> None:
    print(f"FEHLER: {message}", file=sys.stderr)


def _build(args: argparse.Namespace) -> int:
    from tools.vice_testdata.build import FAILED, build_scenario
    from tools.vice_testdata.config import SettingsError, check_prerequisites, load_settings
    from tools.vice_testdata.scenario import ScenarioError, load_all
    from tools.vice_testdata.xdisplay import XServer

    try:
        scenarios = load_all()
    except ScenarioError as error:
        _error(f"ungültige Szenariodatei: {error}")
        return EXIT_USAGE
    if args.list:
        for name, scenario in scenarios.items():
            print(f"{name:20} {scenario.description}")
        return EXIT_OK
    if args.all == bool(args.names):
        _error("entweder Szenarionamen oder --all angeben (nicht beides)")
        return EXIT_USAGE
    names = list(scenarios) if args.all else args.names
    unknown = [name for name in names if name not in scenarios]
    if unknown:
        _error(f"unbekannte Szenarien: {', '.join(unknown)} (vorhanden: {', '.join(scenarios)})")
        return EXIT_USAGE

    try:
        settings = load_settings()
    except SettingsError as error:
        _error(f"Einstellungen: {error}")
        return EXIT_USAGE
    problems = check_prerequisites(settings)
    if problems:
        for problem in problems:
            _error(str(problem))
        return EXIT_USAGE

    settings.make_dirs()
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    failed = False
    try:
        with XServer(settings) as xserver:
            for name in names:
                diag = (args.diag / name) if args.diag else settings.diag_dir / f"{stamp}-{name}"
                print(f"{name}: {scenarios[name].description}")
                result = build_scenario(settings, scenarios[name], xserver, diag)
                if result.status == FAILED:
                    failed = True
                    print(f"FEHLER {name}: {result.message}; Diagnose: {result.diag}", file=sys.stderr)
                else:
                    image = settings.real_dir / f"{name}.dhd.xz"
                    size = image.stat().st_size // 1024 if image.exists() else 0
                    detail = f": {image.name} ({size} KB), {name}.expected.json" if result.status == "OK" else ""
                    print(f"{result.status} {name}{detail}")
    except KeyboardInterrupt:
        print("Abgebrochen; gestartete Prozesse wurden beendet, test_data/real/ ist unverändert.", file=sys.stderr)
        return EXIT_INTERRUPTED
    return EXIT_FAILED if failed else EXIT_OK


def _scrub(args: argparse.Namespace) -> int:
    from tools.vice_testdata.scrub import ScrubError, format_report, scrub_community

    try:
        result = scrub_community(args.source, args.target, force=args.force, xz=args.xz)
    except (ScrubError, OSError) as error:
        _error(str(error))
        return EXIT_USAGE
    print(format_report(result))
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    # Warnings of the parser (e.g. "reicht über das Dateiende") are wanted here.
    logging.getLogger("cmd_partitionscout").addHandler(logging.NullHandler())
    parser = _parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return EXIT_OK
    if args.command == "build":
        if sys.version_info < (3, 11):
            _error("build braucht Python ≥ 3.11 (tomllib)")
            return EXIT_USAGE
        return _build(args)
    return _scrub(args)
