# Implementation Plan: Veröffentlichen mit frischer Historie

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-20 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/033-veroeffentlichen-frische-historie/spec.md`

## Summary

Ein neues Entwicklerwerkzeug `python -m tools.publish` hat zwei Befehle:

- `check` prüft den Stand von `HEAD` auf private Daten.
- `build` erzeugt daraus in einem Ordner außerhalb des Projekts ein neues Git-Repo mit genau einem Commit, ohne Remote und ohne Push.

**Woher die Dateien kommen**: Das Werkzeug liest sie direkt aus der Objektdatenbank, mit `ls-tree` und `cat-file --batch`. Geprüft wird also genau das, was committet wird. Der Commit entsteht mit `git fast-import`, mit Zeitstempel in UTC (research R1, R3).

**Gegenprüfung nach dem Commit**: Pfade, Modi und Blob-Hashes müssen dem Ausgangscommit ohne die Ausnahmeliste entsprechen. Gleiche Blob-Hashes beweisen byte-gleiche Dateien.

**Die Prüfung auf private Daten** sucht:

- Home-Pfade und Benutzername (aus der Umgebung),
- E-Mail-Adressen,
- Schlüssel und Tokens,
- persönliche Suchbegriffe aus `~/.config/cmd-partitionscout/publish.toml`.

Die mit xz gepackten Testabbilder werden dafür entpackt. Das dauert für das ganze Repo etwa 27 s (research R4). Freigaben gelten je Wert und Datei (Klärung 2).

## Technical Context

**Language/Version**: Python ≥ 3.11 für das Werkzeug (`tomllib`, wie der Testdaten-Generator). mypy prüft wie bisher für 3.10, `tomllib` ist dort schon ausgenommen. Entwickelt mit Python 3.14.

**Primary Dependencies**: nur die Standardbibliothek (`argparse`, `subprocess`, `lzma`, `re`, `tomllib`, `getpass`, `shutil`, `dataclasses`) und das Programm `git` (gemessen mit 2.53.0; nötig sind `ls-tree -z`, `cat-file --batch`, `fast-import`, `status --porcelain=v1 -z`, `--no-optional-locks` ab git 2.15).

**Storage**: Dateien. Einstellungsdatei außerhalb des Repos, Ziel-Repo außerhalb des Projekts. Im Projekt wird nichts geschrieben.

**Testing**: pytest mit temporären Git-Repos in `tmp_path`, eigene Git-Konfiguration je Test (research R11). Neue Dateien `tests/test_publish_rules.py`, `tests/test_publish_settings.py`, `tests/test_publish_build.py`, `tests/test_publish_cli.py`.

**Target Platform**: Entwicklungsrechner unter Linux (gemessen); Windows und macOS laut FR-020, berücksichtigt bei Pfaden, schreibgeschützten Objektdateien und `core.autocrlf` (research R2, R10).

**Project Type**: Entwicklerwerkzeug (CLI) im bestehenden Projekt. Die Anwendung ändert sich nicht.

**Performance Goals**: `check` und `build` auf dem ganzen Repo ≤ 2 min (SC-001; gemessen ~27 s für die Prüfung). Die Testsuite wird höchstens um etwa 5 s langsamer, weil der Test am echten Repo die xz-Dateien auslässt (research R11).

**Constraints**:
- Kein Netz, kein Push, kein Remote (FR-004).
- Projekt unverändert, auch der Index (FR-005, `--no-optional-locks`).
- Persönliche Daten nie im Repo: Suchbegriffe, Identität und persönliche Freigaben stehen nur in der Einstellungsdatei. Funde von Suchbegriffen werden in der Ausgabe nicht wiederholt.
- Kommentare englisch, Ausgaben deutsch, Commit-Nachricht englisch (CLAUDE.md).

**Scale/Scope**: 654 Dateien im Repo, davon 81 xz-Dateien, 2,2 GiB entpackt. Geschätzt rund 600 Zeilen Werkzeug und 60 bis 80 Tests.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` ist nur die Vorlage ohne Grundsätze. Als Prüfsteine gelten die Regeln aus CLAUDE.md:

| Regel | Status |
|---|---|
| Neues Entwicklerwerkzeug mit komplettem Spec-Kit-Durchlauf | ✅ Spec, Clarify, Plan; danach Tasks und Implement |
| Nur lokal, niemals pushen, Commit nur auf Wunsch, auf `master` | ✅ Das Werkzeug pusht selbst nie (FR-004). Der Push des neuen Repos bleibt ein Schritt von Hand, den der Entwickler ausdrücklich auslöst |
| Kommentare und Docstrings englisch, Ausgaben und Docs deutsch | ✅ Begründungen in `rules.py` englisch; die Ausgabe nennt Pfad und Begründung |
| Analyse-Log bei Änderungen an der Auswertung mitziehen | ✅ nicht betroffen (FR-022, research R12) |
| Offene Punkte in `docs/OFFENE_PUNKTE.md` pflegen | ✅ Punkt „Mit frischer Historie veröffentlichen“ ergänzen (Werkzeug vorhanden), nach dem ersten echten Lauf abhaken |

Nach Phase 1 erneut geprüft: keine Verstöße.

## Project Structure

### Documentation (this feature)

```text
specs/033-veroeffentlichen-frische-historie/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── publish-command.md
├── checklists/
│   └── requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
tools/publish/
├── __init__.py
├── __main__.py         # python -m tools.publish → cli.main()
├── errors.py           # UsageError, GitError (added during implementation)
├── cli.py              # argparse, check/build, output, exit codes (R9)
├── rules.py            # EXCLUSIONS, generic ALLOW list, patterns of the finding kinds (R5, R6)
├── settings.py         # publish.toml → Settings, Identity validation (R7, R8)
├── source.py           # read-only git access to the project: branch, clean, ls-tree, cat-file (R1, R2)
├── scan.py             # privacy scan over SourceFile → ScanReport, incl. xz (R4, R5)
└── build.py            # target folder, init, fast-import, checkout, cross-check, cleanup (R1, R3, R10)
tests/
├── publish_helpers.py  # temporary git repos with their own config (R11)
├── test_publish_rules.py
├── test_publish_settings.py
├── test_publish_build.py
└── test_publish_cli.py
pyproject.toml          # mypy files += "tools/publish"
docs/VEROEFFENTLICHEN.md   # neu: Anleitung (deutsch), Einstellungsdatei, Ablauf bis zum Push
docs/OFFENE_PUNKTE.md      # Punkt „Mit frischer Historie veröffentlichen“ fortschreiben
README.md / README.de.md   # Abschnitt Entwicklung: ein Satz zu tools.publish (gemeinsam ändern)
```

**Structure Decision**: Eigenes Paket unter `tools/` wie `tools/vice_testdata/`. Ein Modul je Aufgabe, damit Prüfung (`scan.py`, `rules.py`) und Dateiauswahl (`source.py`) später für den offenen Punkt „Spätere Stände veröffentlichen“ wiederverwendbar sind, ohne dass jetzt mehr gebaut wird. Das Werkzeug importiert nichts aus `src/` und nichts aus `tools/vice_testdata/`. Ein ähnlicher Test wie `test_tool_needs_only_the_standard_library` beim Testdaten-Generator prüft, dass nur die Standardbibliothek importiert wird.

## Complexity Tracking

Keine Verstöße, nichts zu rechtfertigen.
