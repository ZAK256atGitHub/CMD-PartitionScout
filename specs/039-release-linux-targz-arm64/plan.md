# Implementation Plan: Linux-Release zusätzlich als tar.gz und für arm64

**Branch**: `nicht erstellt` (Arbeit auf `develop` im Klon) | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/039-release-linux-targz-arm64/spec.md`

## Summary

Der Release-Workflow aus Spec 038 baut künftig auf zwei Matrix-Einträgen: x86_64 auf `ubuntu-22.04` (glibc 2.35, unverändert) und aarch64 auf `ubuntu-24.04-arm` (glibc 2.39, weil Qt for Python 6.12.1 für aarch64 nur als `manylinux_2_39` vorliegt, R1). `python -m tools.release bauen` erkennt die Architektur, lädt die passenden AppImage-Werkzeuge mit fester Prüfsumme (R3) und schreibt neben dem AppImage ein tar.gz mit genau einem obersten Ordner: PyInstaller-Ordner, Desktop-Vorlage, Symbole, `README.txt` und das POSIX-Skript `install-menu-entry.sh`, das Menüeintrag und Symbole im XDG-Datenordner des Benutzers anlegt, ersetzt oder mit `--remove` entfernt (R4, R5). Je Architektur prüft der Workflow die Bestandsliste am entpackten Archiv und startet AppImage und Archiv-Programm im Selbsttest (R7). Die gemeinsame `SHA256SUMS` entsteht erst im Job `veroeffentlichen` mit dem neuen Befehl `pruefsummen` (R6). Release-Text, README (beide Sprachen) und `docs/VEROEFFENTLICHEN.md` nennen die vier Pakete und die Mindestanforderung je Architektur (R9, R12).

## Technical Context

**Language/Version**: Python ≥ 3.11 für `tools/`, Bau mit Python 3.14 (beide Architekturen, R2); POSIX-`sh` für das Skript zum Einbinden; GitHub-Actions-YAML.

**Primary Dependencies**: unverändert PySide6_Essentials/shiboken6 6.12.1 (Lock-Datei), PyInstaller 6.22.3 und Hooks (`packaging/requirements-build.txt`); neu die aarch64-Fassungen von appimagetool 1.9.1 und `type2-runtime` 20251108 (R3); `tarfile` aus der Standardbibliothek.

**Storage**: Dateien: `packaging/linux/install-menu-entry.sh`, `packaging/linux/README.txt`, `packaging/licenses/inventory.json` (erweitert); Ergebnisse in `dist/release/`.

**Testing**: pytest: `tests/test_release_workflow.py` und `tests/test_release_tool.py` erweitert, neu `tests/test_install_menu_entry.py` (R11). PyInstaller, AppImage und tar.gz entstehen nicht in `tools.check`, sondern im Workflow (Probebau) und im lokalen Probebau (quickstart.md).

**Target Platform**: Linux x86_64 mit glibc ≥ 2.35 und Linux aarch64 mit glibc ≥ 2.39, X11 und Wayland; Bau auf `ubuntu-22.04` bzw. `ubuntu-24.04-arm`.

**Project Type**: Entwicklerwerkzeuge und Infrastruktur (Bau, Workflow) plus ein Skript für Anwender; die Anwendung selbst ändert sich nicht.

**Performance Goals**: Release-Lauf ≤ 45 min (SC-005), jedes Paket ≤ 200 MB (SC-006), Starttest je Paket ≤ 60 s.

**Constraints**: Regeln aus Spec 038 unverändert (Schreibrecht nur in `veroeffentlichen`, keine Secrets außer `GITHUB_TOKEN`, nur `actions/*`, kein halbes Release, nichts überschreiben); Skript ohne Administratorrechte, schreibt nur unter dem XDG-Datenordner; Ausgaben und Texte für Anwender deutsch (Skript und `README.txt` zusätzlich englisch), Code und Kommentare englisch.

**Scale/Scope**: `tools/release/build.py` (+~80 Zeilen), `notes.py` (+~50), `cli.py` (+~15), Workflow (+~25), Skript (~120 Zeilen), `README.txt`, Bestandsliste (1 neuer Eintrag plus Einträge aus dem arm64-Probebau), 3 Testmodule, Docs in 4 Dateien.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` ist nur die Vorlage; Prüfsteine sind die Regeln aus CLAUDE.md:

| Regel | Status |
|---|---|
| Neues Feature mit komplettem Spec-Kit-Durchlauf | ✅ Specify (2 Klärungen), Plan (1 Klärung: arm64 auf Ubuntu 24.04); danach Tasks, ggf. Analyze, Implement |
| `develop` nie pushen; nach GitHub nur mit `an_GitHub_senden`, Tags nur mit `release_erstellen`, beides auf ausdrücklichen Wunsch | ✅ unverändert; Probebau auf GitHub (quickstart.md 4) setzt ein vom Entwickler gewünschtes Senden voraus |
| Kein Force-Push, kein `--no-verify`, keine Pull Requests | ✅ nicht berührt |
| Keine privaten Daten veröffentlichen | ✅ neue Dateien (Skript, README.txt, Lizenztexte) laufen durch `python -m tools.publish check` (FR-015) |
| Kommentare englisch, Oberfläche/Meldungen/Docs deutsch, README.md/README.de.md gemeinsam | ✅ Skript-Meldungen deutsch/englisch nach Systemsprache (Ausnahme begründet: Anwender ohne deutsche Sprache); README beide gemeinsam |
| Analyse-Log mitziehen | ✅ nicht betroffen (R12): Auswertung, `analyse_disk_set` und Snapshots unverändert |
| Offene Punkte pflegen | ✅ R12 |

Nach Phase 1 erneut geprüft: keine Verstöße.

## Project Structure

### Documentation (this feature)

```text
specs/039-release-linux-targz-arm64/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── release-workflow.md
│   └── archive.md
├── checklists/
│   └── requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
.github/workflows/release.yml        # matrix x86_64 + aarch64, archive checks, pruefsummen (contracts/release-workflow.md)
packaging/
├── linux/install-menu-entry.sh      # new: menu entry in the user's XDG data folder (contracts/archive.md)
├── linux/README.txt                 # new: short guide inside the archive (German and English)
└── licenses/inventory.json          # entry for the script; versions name both Ubuntu releases; arm64 findings
tools/release/
├── build.py                         # architecture, downloads per architecture, make_archive, no SHA256SUMS
├── notes.py                         # ARCHITECTURES, appimage_name/archive_name, release notes for four packages
├── cli.py                           # new command pruefsummen
└── elf.py                           # docstring only
tests/
├── test_release_workflow.py         # matrix, archive checks, checksums in the publish job
├── test_release_tool.py             # names, downloads, archive layout, notes, pruefsummen
└── test_install_menu_entry.py       # new: script in a temporary data folder
README.md / README.de.md             # Linux section: choose architecture, AppImage, tar.gz (together)
docs/VEROEFFENTLICHEN.md             # four packages, two runners
docs/OFFENE_PUNKTE.md                # done item for Spec 039
```

**Structure Decision**: Alles bleibt in den Orten aus Spec 038: Bau-Logik in `tools/release/`, Paket-Beschreibungen unter `packaging/`. Das Skript liegt neben der Desktop-Datei in `packaging/linux/`, weil es nur ins Linux-Archiv kommt.

## Complexity Tracking

| Abweichung | Warum nötig | Einfachere Alternative verworfen, weil |
|---|---|---|
| Zwei Bau-Systeme (Ubuntu 22.04 und 24.04) mit verschiedener Mindestanforderung | Qt for Python 6.12.1 für aarch64 braucht glibc 2.39 (R1) | Ein gemeinsames 24.04 hebt auch x86_64 auf glibc 2.39 und schließt Ubuntu 22.04/Debian 12 aus; ältere PySide6 nur für arm64 bräuchte zweite Lock-Datei und zweite Qt-Lizenzhinweise |
| Shell-Skript statt Python im Archiv | Das Paket hat kein freistehendes `python3` | Anleitung zum Kopieren von Hand: vom Entwickler zugunsten des Skripts entschieden |
