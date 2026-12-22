---

description: "Task list for Spec 040: Windows-Release als portables ZIP für x64 und ARM64"
---

# Tasks: Windows-Release als portables ZIP für x64 und ARM64

**Input**: Design documents from `/specs/040-release-windows/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (release-workflow.md, windows-package.md), quickstart.md

**Tests**: Verlangt von FR-008, FR-009 und FR-016. ZIP-Bau und Start der `.exe` entstehen nur im Workflow (Probebau, quickstart.md 3).

**Organization**: Nach User Stories in der Reihenfolge des Plans: US3 (Windows-Tests, P1) vor US1 (Paket, P1), weil die Dateisperre zuerst stimmen muss; dann US4 (Workflow, P2) und US2 (Texte, P2).

**Sprache**: Code und Kommentare englisch, Meldungen und Texte für Anwender deutsch; `README.txt` und Release-Text deutsch und englisch (CLAUDE.md). Analyse-Log nicht betroffen (R13); Snapshots `tests/snapshots/analysis_log-*.json` bleiben unverändert.

**Senden**: Aufgaben mit „nur auf Wunsch“ warten auf den Entwickler. Commits ebenso.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: parallel möglich (andere Datei, keine offene Abhängigkeit)
- **[Story]**: US1–US4 aus spec.md

---

## Phase 1: Setup

- [X] T001 Vergleichsstand für FR-014 vor jeder Änderung: lokaler Linux-Probebau nach `specs/039-release-linux-targz-arm64/quickstart.md` Abschnitt 2; sortierte Dateiliste des tar.gz und beide Dateinamen im Scratchpad ablegen, Anzahl der Dateien und Größen als Nachtrag in `specs/040-release-windows/research.md`

---

## Phase 2: Foundational (blockiert alle Stories)

- [X] T002 Neu `.gitattributes` mit `* -text` und englischem Kommentar (R4); danach darf `git status` keine weiteren geänderten Dateien zeigen

**Checkpoint**: Ein Checkout unter Windows liefert dieselben Bytes wie unter Linux.

---

## Phase 3: User Story 3 – Entwickler prüft den Stand auch unter Windows (Priority: P1) 🎯 MVP

**Goal**: Die Dateisperre funktioniert auf echtem Windows, und die Tests laufen dort bei jedem Senden.

**Independent Test**: Lauf „Checks“ auf GitHub: `check` und `check_windows` grün, jeder übersprungene Test nennt einen systembedingten Grund.

### Tests für User Story 3

- [X] T003 [P] [US3] Neu `tests/lock_helpers.py` nach R4: Kontext `locked_by_other(path)` und `is_locked(path)` mit dem echten Backend des Systems, Markierung für Tests, die Leserechte mit `chmod(0o000)` entziehen (übersprungen als root und unter Windows, mit Grund; `os.geteuid` nur aufrufen, wo es existiert)
- [X] T004 [P] [US3] `tests/test_file_lock.py` aufteilen: reine `fcntl`-Tests nach neu `tests/test_file_lock_linux.py` (`pytest.importorskip("fcntl")`), systemunabhängige bleiben; die bisherige `msvcrt`-Nachbildung durch Tests mit einem nachgebildeten API-Objekt ersetzen: Aufrufparameter, jede Fehlerzuordnung aus R3, Handle wird bei gescheiterter Sperre geschlossen, zweites `release()` tut nichts (data-model.md WindowsFileLock)
- [X] T005 [P] [US3] Neu `tests/test_file_lock_windows.py` (sonst `skipif` mit Grund), ohne Nachbildung: jede Zeile der Tabelle „Dateisperre unter Windows“ in `contracts/windows-package.md`; „kein Leserecht“ mit `icacls <Datei> /deny` für den laufenden Benutzer herstellen und danach zurücknehmen; fremde Zugriffe aus einem eigenen Python-Prozess; während der Sperre vollständiges Lesen im eigenen und fremden Prozess und über `mmap`, Schreiben und Löschen scheitern, nach `release()` gelingen beide

### Umsetzung für User Story 3

- [X] T006 [US3] `src/cmd_partitionscout/file_lock.py`: `WindowsFileLock` neu nach R3 und data-model.md WindowsFileLock (`CreateFileW`, `LockFileEx`, `UnlockFileEx`, `CloseHandle` über `ctypes` mit gesetzten `argtypes`/`restype` und `use_last_error=True`), API als übergebbares kleines Objekt; das Modul muss unter Linux importierbar und mit `mypy` prüfbar bleiben; `LockResult` und Linux-Backend unverändert
- [X] T007 [US3] `tests/test_main_window.py` und `tests/test_project_file.py`: `fcntl` und `os.geteuid()` durch `tests/lock_helpers.py` ersetzen
- [X] T008 [US3] Übrige Tests in `tests/` auf Windows-Hindernisse durchsehen (fehlendes `encoding=`, feste `/`-Pfade, `sh`, Symlinks, Dateirechte, VICE-Start, noch offene Dateien beim Löschen) und beheben; nur systembedingte Tests überspringen, je mit Grund (FR-008). Fehlende Encoding-Angaben auch in `src/` und `tools/` ergänzen
- [X] T009 [US3] `.github/workflows/check.yml`: Job `check_windows` nach `contracts/release-workflow.md`; `tests/test_ci_workflow.py` anpassen (zwei Jobs, gleiche Python-Version, nur `pytest` unter Windows, kein `PYTHONUTF8`)
- [X] T010 [US3] `python -m tools.check` und `python -m tools.publish check` ohne Funde; `git status tests/snapshots` leer (R13)
- [X] T011 [US3] Prüflauf auf GitHub nach quickstart.md 2 – **Senden nur auf Wunsch**: Fehler unter Windows beheben und wiederholen, bis `check_windows` grün ist; Liste der übersprungenen Tests mit Gründen durchsehen (SC-005); Befunde, besonders zur Sperre, als Nachtrag in `specs/040-release-windows/research.md`

**Checkpoint**: Die Anwendung läuft nachweislich unter Windows aus dem Quelltext; erst danach wird gepackt.

---

## Phase 4: User Story 1 – Windows-Anwender startet die Anwendung ohne Installation (Priority: P1)

**Goal**: `python -m tools.release bauen` erzeugt unter Windows das ZIP nach `contracts/windows-package.md`.

**Independent Test**: Tests aus T012–T017 lokal grün; das Paket selbst prüfen Probebau (T031) und Handtest (T033).

### Tests für User Story 1

- [X] T012 [P] [US1] `tests/test_release_tool.py`: vier Ziele und alle sechs Dateinamen mit und ohne Probe; Architektur aus `win-amd64` und `win-arm64`; unbekanntes Ziel scheitert mit Meldung; `make_zip` mit einem Ersatz-PyInstaller-Ordner nach den Zusicherungen in `contracts/windows-package.md`
- [X] T013 [P] [US1] Neu `tests/test_release_pruning.py`: Ergebnis für Linux-Namen wie bisher (für `prune` gibt es noch keinen Test; zuerst gegen die heutige Fassung in `tools/release/elf.py` schreiben); Windows: Namen ohne Groß/klein, Pfade mit `\`, mehrere Einträge für einen Namen bleiben alle; `tools/release/pe.py` mit nachgebildetem `pefile`, auch die Architektur der `.exe`
- [X] T014 [P] [US1] `tests/test_release_inventory.py`: `systems` Pflicht und gültig, Name je System eindeutig, `check_folder` nutzt nur Einträge des übergebenen Systems, Windows-Pfade, unbekannte DLL wird gemeldet
- [X] T015 [P] [US1] `tests/test_about_info.py`: Hinweise nur für das laufende System, für beide Systeme geprüft (FR-007)
- [X] T016 [P] [US1] `tests/test_selbsttest.py`: Plugins und Plugin-Ordner je System; Bericht nach data-model.md SelfTestReport, auch mit `sys.stdout = None`; Rückgabewert bleibt bei Fehlern ungleich 0
- [X] T017 [P] [US1] `tests/test_app_icon.py`: `app-icon.ico` enthält alle acht Größen aus R6 und stimmt mit einer frischen Darstellung überein

### Umsetzung für User Story 1

- [X] T018 [US1] `tools/release/notes.py`: `Architecture` durch `Target` ersetzen, mit data-model.md Target.system, Target.arch, Target.formats, Target.min_system_de und Target.min_system_en; Ziel des laufenden Systems nach R10; Dateinamen nach data-model.md Package; Aufrufer in `tools/release/build.py` und `tools/release/cli.py` anpassen, Linux-Namen unverändert. `release_notes` und der Matrix-Vergleich in `tests/test_release_workflow.py` nutzen bis T027 und T030 nur die Linux-Ziele, damit `tools.check` in T026 grün ist
- [X] T019 [P] [US1] Neu `tools/release/pruning.py` mit `prune` aus `tools/release/elf.py` (dort bleibt nur das Lesen von `DT_NEEDED`) und Normalisierung je System; neu `tools/release/pe.py`, das die Importtabelle samt verzögerter Importe mit `pefile` liest und es erst beim Aufruf importiert (R5) und die Architektur aus dem Kopf der `.exe` liest (FR-003); Ausnahme für `pefile` in `[[tool.mypy.overrides]]` von `pyproject.toml`, weil es unter Linux fehlt
- [X] T020 [P] [US1] `tools/app_icon.py`: zusätzlich `packaging/windows/app-icon.ico` schreiben (R6); Werkzeug ausführen und die Datei aufnehmen
- [X] T021 [P] [US1] `src/cmd_partitionscout/self_test.py`: Plugins je System und `CMD_PS_SELBSTTEST_BERICHT` (R7, data-model.md SelfTestReport)
- [X] T022 [US1] `packaging/licenses/inventory.json`: `systems` für alle vorhandenen Einträge nach data-model.md InventoryEntry.systems, Eindeutigkeit nach data-model.md InventoryEntry.name; `tools/release/inventory.py` und `src/cmd_partitionscout/about_info.py`: Einträge nach laufendem System filtern, Windows-Pfade und Plugins in `PySide6/plugins/` (R5, R8)
- [X] T023 [US1] Windows-Einträge in `packaging/licenses/inventory.json` und Lizenztexte aus R8 in `packaging/licenses/` aus den Quellen der jeweiligen Projekte; prüfen, ob `qt-third-party.txt` die Windows-Bestandteile von Qt abdeckt, sonst ergänzen. Erst nach dem Filter aus T022, damit „Über“ unter Linux nichts Fremdes zeigt
- [X] T024 [US1] `packaging/cmd-partitionscout.spec`: Zweig je System nach R5 (Symbol, `console=False`, Plugin-Auswahl, kein `opengl32sw.dll`, Lizenztexte nur des eigenen Systems), Linux-Ergebnis unverändert
- [X] T025 [US1] Neu `packaging/windows/README.txt` (deutsch und englisch, Inhalt nach `contracts/windows-package.md`), neu `tools/release/windows.py` mit `make_zip` (R9), Zweig in `tools/release/build.py`: Windows baut das ZIP und bricht vorher ab, wenn die Architektur der `.exe` nicht zum Ziel passt (FR-003); ein anderes System bricht mit deutscher Meldung ab
- [X] T026 [US1] `python -m tools.check`; lokaler Linux-Probebau und Vergleich mit T001: Dateinamen gleich, dieselben Dateien und Bestandteile (FR-014), Bestandsprüfung und Selbsttest bestehen

**Checkpoint**: Alles ohne Windows Prüfbare ist fertig; der Bau unter Windows folgt mit dem Workflow.

---

## Phase 5: User Story 4 – Entwickler veröffentlicht alle Pakete mit demselben Befehl (Priority: P2)

**Goal**: Ein Lauf baut und prüft sechs Pakete; das Release entsteht ganz oder gar nicht.

**Independent Test**: Probebau legt sechs Pakete in vier Artefakten ab, ohne Release.

- [X] T027 [P] [US4] `tests/test_release_workflow.py` nach den Zusicherungen in `contracts/release-workflow.md`: Matrix gleich allen vier Zielen in `tools/release/notes.py` (Einschränkung aus T018 aufheben), `pruefen_windows` mit denselben Befehlen wie `check_windows` in `.github/workflows/check.yml`, das ZIP der Matrix-Architektur wird beim Entpacken mit seinem Namen erwartet, `bauen` braucht beide Prüf-Jobs, Bestandsprüfung und Starttest mit Zeitgrenze je System, Bericht wird immer ausgegeben, Schreibrecht nur in `veroeffentlichen`
- [X] T028 [P] [US4] `tests/test_release_tool.py`: `release_notes` nennt sechs Dateien, Mindestversionen, Start, fehlende Signatur mit Warnung und `certutil`, deutsch und englisch (FR-015)
- [X] T029 [US4] `.github/workflows/release.yml` nach `contracts/release-workflow.md`: Job `pruefen_windows`, Matrix mit vier Einträgen, Windows-Schritte mit `shell: bash`; Linux-Schritte nur unter Linux, sonst unverändert
- [X] T030 [US4] `tools/release/notes.py`: `release_notes` für sechs Pakete nach R12; danach `python -m tools.check` und `python -m tools.publish check`
- [X] T031 [US4] Probebau auf GitHub nach quickstart.md 3 – **Senden nur auf Wunsch**: Bibliotheken ohne Eintrag in `packaging/licenses/` ergänzen und wiederholen, bis alle vier `bauen`-Jobs grün sind; Größen (SC-006), Laufzeit (SC-007), längster Pfad und Fundorte der DLLs als Nachtrag in `specs/040-release-windows/research.md`

**Checkpoint**: Beide Windows-Pakete starten auf ihrer Architektur.

---

## Phase 6: User Story 2 – Anwender versteht die Windows-Warnung und kann den Download prüfen (Priority: P2)

**Goal**: README und Anleitung führen vom Download bis zum offenen Hauptfenster.

**Independent Test**: Handtest nur nach der README durchführen, ohne weiteres Wissen.

- [X] T032 [US2] `README.md` und `README.de.md` gemeinsam: Abschnitt „Windows“ nach R12 mit Systemtyp, Mindestversion, Entpacken vor dem Start, Warnung, `certutil`, Hinweis zu Virenscannern (Edge Cases) und zu Abbildern, die ein anderes Programm geöffnet hat (R3)
- [ ] T033 [US2] Handtest auf Windows x64 nach quickstart.md 4 durch den Entwickler, geführt nur von der README aus T032 (SC-002, SC-003); ARM64, falls ein Gerät da ist. Wortlaut der Warnung und Verhalten mit angehängtem VICE-Abbild als Nachtrag in `specs/040-release-windows/research.md`; Fehler beheben
- [X] T034 [US2] `README.md`, `README.de.md`, `packaging/windows/README.txt` und `tools/release/notes.py` mit dem Befund aus T033 abgleichen (Wortlaut der Warnung, Verhalten bei VICE); überall derselbe Wortlaut

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T035 [P] `docs/VEROEFFENTLICHEN.md`: sechs Pakete, Windows-Tests als Bedingung, neuer Lauf bei fehlendem Runner, Vorgehen bei Bibliotheken ohne Eintrag
- [X] T036 [P] `docs/OFFENE_PUNKTE.md`: Windows erledigt, macOS offen, Hinweis zu Qt 6.13 und Windows 10 (R2), Handtest ARM64 offen, falls nicht erfolgt
- [ ] T037 `python -m tools.check`, `python -m tools.publish check`, Snapshots unverändert (FR-018); Abweichungen vom Plan als Nachtrag in `specs/040-release-windows/research.md`, Status in `specs/040-release-windows/spec.md`. Release nach quickstart.md 5 nur auf Wunsch (SC-001)

---

## Dependencies & Execution Order

- **T001** vor jeder Codeänderung, **T002** vor dem ersten Lauf unter Windows.
- **US3**: T003–T005 → T006 → T007, T008 → T009 → T010 → T011.
- **US1** nach T011: T012–T017 → T018–T021 → T022 → T023 → T024 → T025 → T026. Lokal kann US1 schon beginnen, während T011 auf das Senden wartet.
- **US4** nach US1: T027, T028 → T029, T030 → T031.
- **US2**: T032 (README) jederzeit nach T011 → T033 (Handtest, braucht das Probe-Paket aus T031) → T034.
- **Polish** zuletzt; T035 und T036 parallel, dann T037.

### Parallel Opportunities

- US3: T003, T004, T005 (T004 und T005 nutzen T003 nicht).
- US1: T012–T017, danach T019, T020, T021 neben T018.
- US4: T027, T028. Polish: T035, T036.
- US2: keine.

## Parallel Example: User Story 1

```text
T013 tests/test_release_pruning.py
T014 tests/test_release_inventory.py
T016 tests/test_selbsttest.py
T017 tests/test_app_icon.py
```

## Implementation Strategy

- **MVP**: Phase 1–3. Danach läuft die Anwendung unter Windows aus dem Quelltext, mit Tests abgesichert; das ist auch ohne Paket ein Gewinn.
- Danach US1 und US4 zusammen bis zum grünen Probebau, dann Handtest und Texte.
- Mindestens zwei Runden über GitHub (T011, T031), voraussichtlich mehr. Mehrere Korrekturen je Runde sammeln, weil jede ein öffentlicher Commit auf `master` ist (R14).
