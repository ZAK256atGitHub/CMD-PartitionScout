# Implementation Plan: Release für Linux

**Branch**: `nicht erstellt` (Arbeit auf `develop` im Klon) | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/038-release-linux/spec.md`

## Summary

Ein neuer Befehl `python -m tools.publish release_erstellen` setzt nach Abgleich mit GitHub einen kommentierten Tag `v<Version>` (Version aus `pyproject.toml`, Tagger = No-Reply-Identität) auf den gesendeten `master` und sendet nur diesen Tag; der Pre-Push-Schutz lässt genau solche Tags durch (R12, R13). Der Tag startet `.github/workflows/release.yml`: Job `pruefen` (wie CI plus Versionsabgleich), Job `bauen` als Matrix mit einem Linux-Eintrag auf `ubuntu-22.04` (PyInstaller „onedir“ mit nur `PySide6_Essentials` aus der Lock-Datei, AppImage mit `appimagetool`, Prüfung der Bestandsliste, Starttest über `CMD_PS_SELBSTTEST=1`), Job `veroeffentlichen` (einziger mit Schreibrecht: Release erst als Entwurf mit allen Dateien, dann veröffentlichen) (R1–R11). Von Hand ohne Tag gestartet ist es ein Probebau ohne Release. Die Logik liegt testbar im neuen Paket `tools/release/`. Im Paket zeigt das „Über“-Fenster die echte Version und zusätzlich die Lizenzhinweise aus `packaging/licenses/inventory.json` (R7, R9). README, VEROEFFENTLICHEN, CLAUDE.md und OFFENE_PUNKTE werden fortgeschrieben (R15).

## Technical Context

**Language/Version**: Python ≥ 3.10 für die Anwendung (Selbsttest, `about_info`), ≥ 3.11 für `tools/` (`tomllib`); Bau mit Python 3.14 (R2); GitHub-Actions-YAML.

**Primary Dependencies**: PySide6_Essentials/shiboken6 6.12.1 (aus `requirements-lock.txt`); PyInstaller 6.21.x samt `pyinstaller-hooks-contrib`, fest in `packaging/requirements-build.txt` (R1); `appimagetool`/`type2-runtime` als Download mit Prüfsumme (R5); auf dem Runner `gh`, `actions/checkout@v7`, `actions/setup-python@v7`, `actions/upload-artifact`, `actions/download-artifact` (aktuelle Hauptversion beim Umsetzen per API ermitteln, wie in Spec 035 R5).

**Storage**: Dateien: `packaging/licenses/inventory.json` + Lizenztexte; Bau-Ergebnisse in `dist/` (in `.gitignore`).

**Testing**: pytest (R14): `test_publish_release.py`, `test_publish_guard.py` (erweitert), `test_release_workflow.py`, `test_release_tool.py`, `test_release_inventory.py`, `test_about_info.py` (erweitert), `test_selbsttest.py`. PyInstaller und AppImage laufen nicht in `tools.check`, sondern im Workflow (Starttest) und im lokalen Probebau (quickstart.md).

**Target Platform**: Linux x86_64 mit glibc ≥ 2.35 (Ubuntu 22.04 und neuer), X11 und Wayland; Bau auf `ubuntu-22.04`, Prüfung und Veröffentlichung auf `ubuntu-24.04`.

**Project Type**: Desktop-Anwendung (kleine Erweiterung: Selbsttest, Lizenzhinweise im Paket) plus Entwicklerwerkzeuge und Infrastruktur.

**Performance Goals**: Release-Lauf ≤ 30 min (SC-001), AppImage ≤ 200 MB (SC-006), Starttest ≤ 60 s.

**Constraints**: Schreibrecht nur im Job `veroeffentlichen`, keine Secrets außer `GITHUB_TOKEN`, keine Actions von Dritten (FR-012); Tags nur `vX.Y.Z` auf Commits von `origin/master`, nie ändern oder löschen (FR-003); `an_GitHub_senden` unverändert ohne Tags (FR-004); Tagger nie aus der Git-Konfiguration (Datenschutz, R12); Qt-Bibliotheken austauschbar (FR-016); Ausgaben deutsch, Code und Kommentare englisch.

**Scale/Scope**: ~3 neue Module in `tools/release/` (~400 Zeilen), Erweiterung `tools/publish` (~120 Zeilen), `about_info.py`/`app.py` (~60 Zeilen), eine Workflow-Datei (~120 Zeilen), PyInstaller-Spec, Desktop-Datei, Bestandsliste mit ~10–15 Einträgen und Texten, 7 Testmodule, Docs in 6 Dateien.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` ist nur die Vorlage; Prüfsteine sind die Regeln aus CLAUDE.md:

| Regel | Status |
|---|---|
| Neues Feature mit komplettem Spec-Kit-Durchlauf | ✅ Specify (Klärungen im Dialog), Plan; danach Tasks, ggf. Analyze, Implement |
| `develop` nie pushen, nach GitHub nur mit `an_GitHub_senden` auf ausdrücklichen Wunsch | ✅ unverändert; neu: Tags nur mit `release_erstellen` auf ausdrücklichen Wunsch – die Regel „keine Tags“ war laut Spec 034 vorläufig und wird mit diesem Feature in CLAUDE.md und `docs/VEROEFFENTLICHEN.md` ersetzt (Entscheidung des Entwicklers vom 22.12.2026) |
| Kein Force-Push, kein `--no-verify`, keine Pull Requests | ✅ Tag-Push ohne Force über den Schutz; Tags nie geändert |
| Keine privaten Daten veröffentlichen | ✅ Tagger aus No-Reply-Identität; Prüfung auf private Daten auch für Tags und neue Dateien (FR-020) |
| Kommentare englisch, Oberfläche/Meldungen/Docs deutsch, README.md/README.de.md gemeinsam | ✅ Meldungen von `tools.release` und `release_erstellen` deutsch; README beide gemeinsam |
| Analyse-Log mitziehen | ✅ nicht betroffen (R15): Auswertung und `analyse_disk_set` unverändert; Snapshots unverändert |
| Offene Punkte pflegen | ✅ R15 |

Nach Phase 1 erneut geprüft: keine Verstöße. Der Probebau ohne Release (FR-005) ändert nichts an den Regeln, weil er nichts veröffentlicht.

## Project Structure

### Documentation (this feature)

```text
specs/038-release-linux/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── release-command.md
│   ├── release-workflow.md
│   └── inventory.md
├── checklists/
│   └── requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
.github/workflows/release.yml        # new: release workflow (contracts/release-workflow.md)
packaging/
├── cmd-partitionscout.spec          # new: PyInstaller spec (onedir, copy_metadata, bundle_licenses)
├── requirements-build.txt           # new: pinned PyInstaller for the build
├── linux/cmd-partitionscout.desktop # new: desktop entry (desktop name as in Spec 036)
└── licenses/
    ├── inventory.json               # new: shipped components (contracts/inventory.md)
    └── *.txt                        # new: license texts (Python, Qt third-party, PyInstaller, AppImage runtime, system libs)
tools/release/                       # new: python -m tools.release
├── __main__.py, cli.py              # version_pruefen, bauen, bestand_pruefen, notizen, qt_hinweise
├── build.py                         # PyInstaller, AppDir, AppImage, SHA256SUMS
└── inventory.py                     # load and check the inventory
tools/publish/
├── cli.py                           # new command release_erstellen
├── release.py                       # new: ReleasePlan, checks, tag, push, take back
└── guard.py                         # allow new version tags on origin/master commits
src/cmd_partitionscout/
├── about_info.py                    # version unchanged; frozen: extra notices from bundle_licenses
└── app.py                           # CMD_PS_SELBSTTEST
tests/                               # see R14
README.md / README.de.md             # AppImage download and start (together)
docs/VEROEFFENTLICHEN.md             # section "Release", tag rules
docs/OFFENE_PUNKTE.md                # R15
CLAUDE.md                            # tag rule
```

`dist/` und `build/` stehen schon in `.gitignore`.

**Structure Decision**: Bau-Logik in `tools/release/` (testbar, lokal ausführbar, später für Windows/macOS erweiterbar), Release-Befehl in `tools/publish/`, weil er zum Senden gehört und dessen Einstellungen, Identität und Schutz nutzt. Paket-Beschreibungen (Spec-Datei, Desktop-Datei, Bestandsliste) unter `packaging/`, getrennt von Quelltext und Werkzeugen. Die Anwendung bekommt nur Selbsttest und Lizenzhinweise im Paket.

## Complexity Tracking

| Abweichung | Warum nötig | Einfachere Alternative verworfen, weil |
|---|---|---|
| Regel „keine Tags“ aus CLAUDE.md/Spec 034 wird gelockert | Ein GitHub-Release braucht einen Tag | Workflow setzt den Tag selbst: bräuchte Schreibrecht schon beim Prüfen/Bauen und trennt Tag und lokalen Stand; vom Entwickler zugunsten des Befehls entschieden |
| Bau installiert nur `PySide6_Essentials` statt `PySide6` | Größe und Bauzeit (SC-006) | Metapaket zieht WebEngine/Addons nach; Versionen stammen trotzdem aus der Lock-Datei |
