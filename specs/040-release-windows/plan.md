# Implementation Plan: Windows-Release als portables ZIP für x64 und ARM64

**Branch**: `nicht erstellt` (Arbeit auf `develop` im Klon) | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/040-release-windows/spec.md`

## Summary

Der Release-Workflow bekommt zwei Matrix-Einträge für Windows (`windows-2025` x64, `windows-11-arm`) und einen Windows-Testjob als Bedingung für jeden Bau (R1, R11). `python -m tools.release bauen` erzeugt unter Windows mit derselben PyInstaller-Spec ein ZIP mit eingebettetem Symbol und ohne Konsole (R5, R6, R9). Bestandsliste, Lizenzanzeige und Selbsttest unterscheiden künftig das System (R7, R8). Die Windows-Dateisperre wird neu geschrieben, weil die heutige laut Microsoft-Dokumentation das eigene Lesen blockiert (R3). Die Tests werden Windows-tauglich (R4).

## Technical Context

**Language/Version**: Python ≥ 3.10 (Anwendung), ≥ 3.11 (`tools/`), Bau und Prüfung mit 3.14; GitHub-Actions-YAML.

**Primary Dependencies**: unverändert PySide6_Essentials/shiboken6 6.12.1, PyInstaller 6.22.3; unter Windows `pefile` (kommt mit PyInstaller). Keine neue Abhängigkeit der Anwendung: Sperre über `ctypes`.

**Storage**: Dateien; `packaging/windows/` neu, `packaging/licenses/` erweitert.

**Testing**: pytest unter Linux und Windows; ZIP-Bau und Start nur im Workflow (Probebau).

**Target Platform**: Windows 10 ab 1809 (x64), Windows 11 (ARM64); Linux wie bisher.

**Project Type**: Desktop-Anwendung mit Entwicklerwerkzeugen; Schwerpunkt Bau und Workflow, dazu eine Änderung der Dateisperre.

**Performance Goals**: Release-Lauf ≤ 60 min, ZIP ≤ 200 MB, Starttest ≤ 60 s.

**Constraints**: Regeln aus Spec 038/039 unverändert; Linux-Pakete gleich; kein Windows-Rechner beim Entwickler, Nachweis unter Windows nur über GitHub (R14).

**Scale/Scope**: rund 10 geänderte und 8 neue Code- und Testdateien, 2 Workflows, neue Lizenztexte, 4 Dokumente.

## Constitution Check

`.specify/memory/constitution.md` ist nur die Vorlage; Prüfsteine sind die Regeln aus CLAUDE.md:

| Regel | Status |
|---|---|
| Kompletter Spec-Kit-Durchlauf | ✅ Specify, Plan; danach Tasks, Analyze, Implement |
| `develop` nie pushen, Senden und Tags nur mit den Werkzeugen und auf Wunsch | ✅ jede Prüfrunde auf GitHub wartet auf den Entwickler (R14) |
| Keine privaten Daten | ✅ `python -m tools.publish check` vor jedem Senden |
| Sprache: Code englisch, Oberfläche und Docs deutsch, README gemeinsam | ✅ |
| Analyse-Log mitziehen | ✅ geprüft, nicht betroffen (R13); Windows-Test gegen dieselben Snapshots |
| Offene Punkte pflegen | ✅ Windows abhaken, macOS offen, Hinweis zu Qt 6.13 |

Nach Phase 1 erneut geprüft: keine Verstöße.

## Project Structure

### Documentation (this feature)

```text
specs/040-release-windows/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/release-workflow.md, contracts/windows-package.md
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
.gitattributes                       # new: no line ending conversion
.github/workflows/check.yml          # job check_windows
.github/workflows/release.yml        # job pruefen_windows, matrix with Windows
packaging/
├── cmd-partitionscout.spec          # branch per system
├── windows/app-icon.ico             # new, generated
├── windows/README.txt               # new
└── licenses/                        # field systems, Windows components and texts
src/cmd_partitionscout/
├── file_lock.py                     # Windows lock via CreateFileW/LockFileEx
├── self_test.py                     # plugins per system, report file
└── about_info.py                    # only notices of the running system
tools/
├── app_icon.py                      # writes the .ico
└── release/
    ├── build.py                     # Linux and Windows branch
    ├── windows.py                   # new: make_zip
    ├── notes.py                     # targets, names, release text
    ├── inventory.py                 # systems, Windows paths
    ├── pruning.py                   # new: prune, moved from elf.py
    ├── elf.py                       # only DT_NEEDED
    └── pe.py                        # new: import table via pefile
tests/
├── lock_helpers.py                  # new
├── test_file_lock.py, test_file_lock_linux.py (new), test_file_lock_windows.py (new)
├── test_main_window.py, test_project_file.py   # without fcntl
└── test_release_*.py, test_ci_workflow.py, test_selbsttest.py, test_about_info.py, test_app_icon.py
README.md, README.de.md, docs/VEROEFFENTLICHEN.md, docs/OFFENE_PUNKTE.md
```

**Structure Decision**: Alles bleibt an den Orten aus Spec 038/039. Windows-Eigenes liegt in `packaging/windows/` und `tools/release/windows.py`, damit der Linux-Weg in `build.py` lesbar und unverändert bleibt.

## Umsetzungsreihenfolge

1. Dateisperre und Windows-taugliche Tests, `check_windows`: senden und grün bekommen, bevor gepackt wird.
2. Ziele, Namen, Symbol, Bestandsliste, ZIP-Bau.
3. Release-Workflow und Probebau, Bestandsliste nach Befund ergänzen.
4. Texte, Handtest, offene Punkte.

## Complexity Tracking

| Abweichung | Warum nötig | Einfachere Alternative verworfen, weil |
|---|---|---|
| Sperre mit zwei Mitteln (Freigabemodus und Bytesperre) über `ctypes` | Schutz vor Schreibern und Erkennen einer zweiten Instanz, ohne eigenes Lesen zu blockieren (R3) | `msvcrt.locking` auf Byte 0 blockiert das Lesen; nur eines der beiden Mittel erfüllt je nur eine Anforderung |
| Eigene Behandlung der Importtabellen (`pe.py`) | Lizenzprüfung und Größe: nur wirklich gebrauchte Bibliotheken | Alles mitliefern bringt Qt-Module, Software-OpenGL und deren Lizenzpflichten ohne Nutzen |
