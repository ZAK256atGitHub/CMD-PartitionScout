---

description: "Task list for Spec 042: macOS-Release als DMG für Intel und Apple Silicon"
---

# Tasks: macOS-Release als DMG für Intel und Apple Silicon

**Input**: Design documents from `/specs/042-release-macos/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (release-workflow.md, macos-package.md), quickstart.md

**Tests**: Verlangt von FR-010, FR-011 und FR-017. DMG-Bau und Start der App entstehen nur im Workflow (Probebau, quickstart.md 3).

**Sprache**: Code und Kommentare englisch, Meldungen und Texte für Anwender deutsch; `README.txt` und Release-Text deutsch und englisch. Analyse-Log nicht betroffen (R12); Snapshots bleiben unverändert.

**Senden**: Aufgaben mit „nur auf Wunsch“ warten auf den Entwickler. Commits ebenso.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: parallel möglich (andere Datei, keine offene Abhängigkeit)
- **[Story]**: US1–US4 aus spec.md

---

## Phase 1: Setup

- [X] T001 Vergleichsstand für FR-015: Linux-Probebau des unveränderten Stands im Scratchpad, Dateiliste des tar.gz ablegen; Ergebnis als Nachtrag in `specs/042-release-macos/research.md`

## Phase 2: Foundational

- [X] T002 `tools/release/notes.py`: System `macos` nach data-model.md `Target.system`, `Target.arch`, `Target.formats`; `dmg_name()` nach data-model.md Package; laufendes Ziel für `darwin`; Tests in `tests/test_release_tool.py`
- [X] T003 [P] `src/cmd_partitionscout/about_info.py`, `src/cmd_partitionscout/self_test.py`, `tools/release/inventory.py`: System `macos` mit Plugin `cocoa` (data-model.md Platform plugins); Tests in `tests/test_about_info.py`, `tests/test_selbsttest.py`

---

## Phase 3: User Story 1 – Mac-Anwender startet die Anwendung ohne Python (P1) 🎯 MVP

**Goal**: `python -m tools.release bauen` erzeugt unter macOS das DMG nach `contracts/macos-package.md`.

**Independent Test**: Tests lokal grün; das Paket prüft der Probebau (T022).

- [X] T004 [P] [US1] Neu `tools/release/macho.py`: Architekturen und geladene Bibliotheken einer Mach-O-Datei (einfach und universal2) nur mit der Standardbibliothek (R5); Tests mit im Test erzeugten Dateien in `tests/test_release_pruning.py`
- [X] T005 [US1] Neu `tools/release/macos.py`: Auswahl der Bibliotheken und der Framework-Daten (Links, `Info.plist`) nach R4 und R5, Prüfung der Architektur aller Mach-O-Dateien (FR-003), `make_dmg` mit Wiederholung (R6); Tests in `tests/test_release_pruning.py` und `tests/test_release_tool.py`
- [X] T006 [P] [US1] `tools/app_icon.py`: Mac-Fassung zeichnen und als `.icns` schreiben (R8); **Entwurf dem Entwickler zeigen (FR-005)**, dann `packaging/macos/app-icon.icns` aufnehmen; Tests in `tests/test_app_icon.py`
- [X] T007 [P] [US1] `src/cmd_partitionscout/app_icon.py`: im Mac-Paket kein Fenstersymbol setzen (R8); `src/cmd_partitionscout/main_window.py`: `QuitRole` (R9, FR-009); Tests in `tests/test_app_icon.py` und `tests/test_main_window.py`
- [X] T008 [US1] `tools/release/inventory.py`: Aufbau der App, `.dylib` und Framework-Dateien; `packaging/licenses/inventory.json`: Einträge mit `systems` `macos` nach data-model.md `InventoryEntry.systems` (R3, R13); Tests in `tests/test_release_inventory.py`
- [X] T009 [P] [US1] Neu `packaging/macos/README.txt` nach `contracts/macos-package.md`
- [X] T010 [US1] `packaging/cmd-partitionscout.spec`: Zweig `macos` mit `target_arch` und `BUNDLE` nach `contracts/macos-package.md`; `tools/release/build.py`: `_build_macos` mit strenger Signatur (R4)
- [X] T011 [US1] Linux-Probebau und Vergleich mit T001 (FR-015)

**Checkpoint**: Alles ohne Mac Prüfbare am Paket ist fertig.

---

## Phase 4: User Story 3 – Entwickler prüft den Stand ohne eigenen Mac (P1)

**Goal**: Tests auf beiden Mac-Architekturen, Bildschirmfotos am Lauf.

**Independent Test**: Lauf „Checks“ grün auf beiden Macs; Fotos am Probebau.

- [X] T012 [P] [US3] Neu `tools/release/screenshots.py` und Befehl `bildschirmfotos` in `tools/release/cli.py` nach R10 und data-model.md `Screenshot.name`, data-model.md `Screenshot.image`, data-model.md `Screenshot.view`, data-model.md `Screenshot.dark`; Tests der Szenarien aus FR-013 in neu `tests/test_release_screenshots.py`; Fotos unter Linux ansehen
- [X] T013 [US3] `tests/` auf macOS-Hindernisse durchsehen (`sys.platform`-Weichen, die nur Linux und Windows kennen, Schriftbreiten, `/private`-Pfade, `sh`-Befehle, Dateisystem ohne Groß/klein) und beheben (FR-010); sicherstellen, dass `tests/test_file_lock_linux.py` unter macOS wirklich läuft (FR-011)
- [X] T014 [US3] `.github/workflows/check.yml`: Job `check_macos` nach `contracts/release-workflow.md`; `tests/test_ci_workflow.py`

---

## Phase 5: User Story 4 – Entwickler veröffentlicht alle Pakete mit demselben Befehl (P2)

**Goal**: Ein Lauf baut und prüft acht Pakete; das Release entsteht ganz oder gar nicht.

**Independent Test**: Probebau legt acht Pakete ab, ohne Release.

- [X] T015 [US4] `.github/workflows/release.yml` nach `contracts/release-workflow.md`: `pruefen_macos`, zwei Matrix-Einträge, Mac-Schritte, Fotos als eigenes Artefakt; `tests/test_release_workflow.py`
- [X] T016 [US4] `tools/release/notes.py`: Release-Text für acht Pakete mit Freigabe, `shasum`, Mindestversion und Hinweis auf den fehlenden Handtest (FR-016); `tests/test_release_tool.py`

---

## Phase 6: User Story 2 – Anwender versteht die Sperre beim ersten Start (P2)

**Goal**: README führt vom Download bis zum offenen Hauptfenster.

**Independent Test**: Schritte mit Apples Anleitung vergleichen (R7).

- [X] T017 [US2] `README.md` und `README.de.md` gemeinsam: Abschnitt „macOS“ mit Wahl der Datei, Mindestversion, Freigabe, `shasum -a 256`, Hinweis auf fehlenden Handtest; derselbe Wortlaut wie in `packaging/macos/README.txt` und `tools/release/notes.py`

---

## Phase 7: Polish & Prüfung auf GitHub

- [X] T018 [P] `docs/VEROEFFENTLICHEN.md`: acht Pakete, Mac-Runner, Fotos, Bibliotheken ohne Eintrag
- [ ] T019 [P] `docs/OFFENE_PUNKTE.md`: macOS und CI abhaken; neu: Handtest auf dem Mac, Beglaubigung durch Apple (neue Punkte und Texte eingetragen; abhaken erst, wenn T021 und T022 grün sind)
- [X] T020 `python -m tools.check` und `python -m tools.publish check`; Snapshots in `tests/snapshots/` unverändert (FR-019, R12)
- [ ] T021 [US3] Prüflauf auf GitHub nach quickstart.md 2 – **Commit und Senden nur auf Wunsch**: Fehler unter macOS beheben, bis beide Jobs grün sind; übersprungene Tests durchsehen (SC-005); Befunde in `specs/042-release-macos/research.md`
- [ ] T022 [US4] Probebau nach quickstart.md 3: fehlende Einträge in `packaging/licenses/` ergänzen, bis alle Jobs grün sind; Größen (SC-006) und Laufzeit (SC-007) in `specs/042-release-macos/research.md`
- [ ] T023 [US3] Fotos nach quickstart.md 4 mit dem Entwickler ansehen (SC-008); Darstellungsfehler beheben; Status in `specs/042-release-macos/spec.md`. Release nur auf Wunsch (SC-001)

---

## Dependencies & Execution Order

- T001 vor jeder Codeänderung; T002, T003 vor allen Stories.
- **US1**: T004 → T005 → T010; T006, T007, T009 unabhängig; T008 nach T003; T011 zuletzt.
- **US3**: T012, T013 → T014. **US4**: T015 nach T010 und T012; T016 nach T002. **US2**: T017 nach T009 und T016.
- T020 vor T021 → T022 → T023.

### Parallel Opportunities

- T004, T006, T007, T009, T012 (verschiedene Dateien); T018, T019.

## Implementation Strategy

- **MVP**: Phase 1–3 und der Prüflauf (T021): Die Anwendung läuft nachweislich unter macOS.
- Alles lokal Prüfbare wird vor dem ersten Senden fertig, weil jede Runde ein öffentlicher Commit auf `master` ist.
