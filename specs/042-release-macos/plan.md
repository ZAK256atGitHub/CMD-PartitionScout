# Implementation Plan: macOS-Release als DMG für Intel und Apple Silicon

**Branch**: `nicht erstellt` (Arbeit auf `develop` im Klon) | **Date**: 2026-12-23 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/042-release-macos/spec.md`

## Summary

Der Release-Workflow bekommt zwei Matrix-Einträge für macOS (`macos-15`, `macos-15-intel`) und einen Testjob auf beiden Architekturen als Bedingung für jeden Bau (R1, R11). `python -m tools.release bauen` erzeugt unter macOS mit derselben PyInstaller-Spec eine ad hoc signierte App und daraus ein DMG (R4–R6). Bestandsliste, Lizenzanzeige und Selbsttest kennen das System `macos` (R3, R13). Ein neuer Befehl legt Bildschirmfotos der Testszenarien ab (R10). Dazu kommen ein eigenes Symbol (R8) und die richtige Lage von „Beenden“ (R9).

## Technical Context

**Language/Version**: Python ≥ 3.10 (Anwendung), ≥ 3.11 (`tools/`), Bau und Prüfung mit 3.14; GitHub-Actions-YAML.

**Primary Dependencies**: unverändert PySide6_Essentials/shiboken6 6.12.1, PyInstaller 6.22.3; `hdiutil`, `codesign`, `lipo` von macOS. Keine neue Abhängigkeit.

**Storage**: Dateien; `packaging/macos/` neu, `packaging/licenses/` erweitert.

**Testing**: pytest unter Linux, Windows und macOS; DMG-Bau und Start nur im Workflow (Probebau).

**Target Platform**: macOS ab 14.4 auf Intel und Apple Silicon; Linux und Windows wie bisher.

**Project Type**: Desktop-Anwendung mit Entwicklerwerkzeugen; Schwerpunkt Bau und Workflow.

**Performance Goals**: Release-Lauf ≤ 60 min, DMG ≤ 200 MB.

**Constraints**: Linux- und Windows-Pakete gleich; kein Mac beim Entwickler, Nachweis nur über GitHub.

**Scale/Scope**: rund 10 geänderte und 5 neue Code- und Testdateien, 2 Workflows, 4 Dokumente.

## Constitution Check

`.specify/memory/constitution.md` ist nur die Vorlage; Prüfsteine sind die Regeln aus CLAUDE.md:

| Regel | Status |
|---|---|
| Kompletter Spec-Kit-Durchlauf | ✅ |
| `develop` nie pushen, Senden und Tags nur mit den Werkzeugen und auf Wunsch | ✅ jede Prüfrunde auf GitHub wartet auf den Entwickler |
| Keine privaten Daten | ✅ `python -m tools.publish check` vor jedem Senden |
| Sprache: Code englisch, Oberfläche und Docs deutsch, README gemeinsam | ✅ |
| Analyse-Log mitziehen | ✅ geprüft, nicht betroffen (R12) |
| Offene Punkte pflegen | ✅ macOS und CI abhaken, Handtest und Beglaubigung neu |

Nach Phase 1 erneut geprüft: keine Verstöße.

## Project Structure

### Documentation (this feature)

```text
specs/042-release-macos/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/release-workflow.md, contracts/macos-package.md
├── checklists/requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
.github/workflows/check.yml, release.yml
packaging/
├── cmd-partitionscout.spec          # macOS branch with BUNDLE
├── macos/app-icon.icns, README.txt  # new
└── licenses/                        # macOS components
src/cmd_partitionscout/
├── about_info.py, self_test.py      # system macos
├── app_icon.py                      # no window icon in the macOS package
└── main_window.py                   # QuitRole
tools/
├── app_icon.py                      # writes the .icns
└── release/
    ├── macho.py, macos.py, screenshots.py   # new
    └── build.py, cli.py, notes.py, inventory.py
tests/                               # test_release_*, test_ci_workflow, test_selbsttest, test_about_info, test_app_icon, test_main_window
README.md, README.de.md, docs/VEROEFFENTLICHEN.md, docs/OFFENE_PUNKTE.md
```

**Structure Decision**: wie Spec 040; Mac-Eigenes liegt in `packaging/macos/` und `tools/release/macos.py`.

## Umsetzungsreihenfolge

1. Ziele, Namen, Mach-O-Leser, Bestandsliste, Bau, Symbol, Fotos: alles unter Linux Prüfbare.
2. Workflows und Texte.
3. Senden (nur auf Wunsch): Tests unter macOS grün bekommen, dann Probebau und Bestandsliste nach Befund.
4. Fotos ansehen, offene Punkte, Abschluss.

Anders als bei Spec 040 wird erst gebaut und dann gesendet, weil an der Dateisperre nichts zu ändern ist und jede Runde ein öffentlicher Commit ist.

## Complexity Tracking

| Abweichung | Warum nötig | Einfachere Alternative verworfen, weil |
|---|---|---|
| Eigener Mach-O-Leser | Architekturprüfung und Aussortieren, unter Linux testbar | `macholib` gibt es nur in der Bau-Umgebung auf dem Mac |
