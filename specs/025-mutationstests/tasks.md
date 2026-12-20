---

description: "Aufgabenliste für Spec 025: Mutationstests auf Basis echter Abbilder"
---

# Tasks: Mutationstests auf Basis echter Abbilder

**Input**: Design documents from `/specs/025-mutationstests/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/mutation-catalog.md](contracts/mutation-catalog.md), [quickstart.md](quickstart.md)

**Tests**: Das Feature besteht selbst aus Tests; die Testaufgaben sind die Umsetzung. Behebungen in `src/` (US3) bekommen eigene Tests.

**Organization**: Aufgaben nach User Story. US1 und US2 (beide P1) teilen sich den Katalog: US1 legt Katalog und Absturzprüfung an, US2 ergänzt Erwartungen und Abdeckungsregel. US3 behandelt die Befunde.

**Analyse-Log**: betroffen (research R8). Behebungen ziehen `analysis_log.py`, `GLOSSARY`, `tests/test_analysis_log.py` und ggf. `tools/vice_testdata/evaluate.py` mit (CLAUDE.md).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: parallel möglich (andere Datei, keine offene Abhängigkeit)
- **[Story]**: US1, US2, US3 aus spec.md

---

## Phase 1: Setup

**Purpose**: Gerüst der Testhilfen

- [X] T001 Neues Testhilfsmodul `tests/mutations.py` anlegen (Docstring mit Verweis auf Spec 025 und contracts/mutation-catalog.md, Python ≥ 3.10, nur Standardbibliothek und `cmd_partitionscout`, kein pytest-Import)
- [X] T002 [P] Neues Testhilfsmodul `tests/log_coverage.py` anlegen (Docstring, Verweis auf Spec 017 und research R6)

---

## Phase 2: Foundational

**Purpose**: Strukturen, Bausteine und Ausgangsabbilder, auf denen alle Stories aufbauen

**⚠️ CRITICAL**: Vor den User Stories fertigstellen

- [X] T003 `Structures` und `structures(path)` in `tests/mutations.py` umsetzen: Lage von Signatur, Konfigurationsblock, Plätzen der Laufwerkstabelle, Tabellensektoren, Partitionseinträgen samt Feldern und Partitionen aus der Auswertung des Originals ermitteln (data-model.md `Structures.x_blocks`, `Structures.signature`, `Structures.config_block`, `Structures.drive_slot`, `Structures.table_sector`, `Structures.entry`, `Structures.entry_field`, `Structures.partition`, `Structures.files`); Lage der Laufwerkstabelle aus `src/cmd_partitionscout/dev_block.py` bzw. `disk_set.py` übernehmen, nicht neu erfinden; Fehler, wenn eine angefragte Struktur im Abbild nicht existiert
- [X] T004 Bausteine für Beschädigungen in `tests/mutations.py`: `truncate`, `set_bytes`, `remove`, `resize`, `add_file` (data-model.md `Mutation.apply`, Operationen); jede schreibt nur innerhalb des Zielordners
- [X] T005 Datenklassen `Mutation` und `Expected` in `tests/mutations.py` (data-model.md `Mutation.name`, `Mutation.scenario`, `Mutation.dhd_only`, `Mutation.kind`, `Mutation.apply`, `Mutation.expected`, `Mutation.gui_sample`, `Expected.step`, `Expected.severity`, `Expected.keyword`, `Expected.outcome`, `Expected.open_item`); `kind` als feste Menge der vier Arten aus FR-003; `Expected.severity` und `Expected.keyword` vorläufig optional (`None`), weil T009 sie erst in T019 füllt
- [X] T006 `prepare(mutation, pristine_dir, target_dir)` in `tests/mutations.py`: Satz bzw. nur DHD-Datei (`Mutation.dhd_only`) kopieren, `apply` ausführen, DHD-Pfad zurückgeben; Abbruch, wenn `target_dir` unter `test_data/` liegt (SC-006, wie `real_images.unpack`)
- [X] T007 Sitzungsweites Entpacken der Ausgangsabbilder (research R5) als Fixture `pristine_image(name)` in `tests/conftest.py`: jedes Szenario einmal je Testlauf über `real_images.unpack` in einen Ordner aus `tmp_path_factory`; Satz wird nur gelesen; für `viele_luns` den vorhandenen geteilten Satz wiederverwenden
- [X] T008 Einheitentests der Testhilfen in `tests/test_mutations.py`: `structures()` für `klein`, `folgesektoren`, `luns_grenze` (X = 384, Tabellensektor 0 bei `X·512 + $10000`, Feldlagen); jeder Baustein verändert genau das Erwartete; `prepare()` verweigert Ziel unter `test_data/`

**Checkpoint**: Strukturen und Bausteine geprüft

---

## Phase 3: User Story 1 – Beschädigte Abbilder führen nie zu einem Absturz (P1) 🎯 MVP

**Goal**: Katalog und systematischer Durchlauf laufen ohne Ausnahme und in begrenzter Zeit; Stichprobe im Hauptfenster stürzt nicht ab.

**Independent Test**: `python -m pytest -q tests/test_mutations.py -k "mutation or sweep" tests/test_mutations_gui.py` grün; keine Ausnahme, jede Auswertung ≤ 0,5 s.

- [X] T009 [US1] Katalog `CATALOG` in `tests/mutations.py` mit allen Zeilen aus contracts/mutation-catalog.md „Mindestinhalt“ füllen, mindestens 40 Einträge über mindestens 4 Szenarien (SC-001); Stellen relativ zu `Structures`; zunächst nur `Expected.step` und `Expected.outcome` aus dem beobachteten Verhalten, jeweils mit kurzem Kommentar, warum es plausibel ist; `Mutation.gui_sample` für 5–8 Einträge, mindestens einer je Art (FR-009a)
- [X] T010 [US1] `test_originals_have_no_errors[<szenario>]` in `tests/test_mutations.py`: jedes im Katalog benutzte Szenario hat im Log keinen Fehler (FR-009)
- [X] T011 [US1] `test_catalog_is_complete` in `tests/test_mutations.py`: Validierungsregeln aus data-model.md `Mutation` (Namen eindeutig, ≥ 40, ≥ 4 Szenarien mit LUN-Satz, alle Arten, 5–8 `gui_sample` mit jeder Art)
- [X] T012 [US1] `test_mutation[<name>]` in `tests/test_mutations.py` (parametrisiert über `CATALOG`, ID = `Mutation.name`): `prepare` in `tmp_path`, `analyse()` aus `tests/test_analysis_log.py` ausführen, Zeit ≤ 0,5 s, keine Ausnahme, `Expected.outcome` prüfen (FR-006, FR-007 Teil Ergebnis)
- [X] T013 [US1] `sweep_variants(path)` in `tests/mutations.py` nach research R1 (Bytes von `Structures.config_block` und `Structures.table_sector` 0–1; je Byte die ersten drei vom Original verschiedenen Werte aus `orig^$FF`, `$00`, `$FF`, `orig^$01`, `orig^$80`; data-model.md `SweepVariant.offset`, `SweepVariant.value`)
- [X] T014 [US1] `test_byte_sweep_never_fails` in `tests/test_mutations.py`: eine Kopie von `folgesektoren`, Byte an Ort und Stelle setzen, `analyse()`, zurückschreiben; `faulthandler.dump_traceback_later(60, exit=True)` um den Lauf (research R2); Fehlermeldung nennt Position und Wert; Ausnahmen sammeln und am Ende alle melden statt beim ersten abzubrechen
- [X] T015 [P] [US1] `tests/test_mutations_gui.py`: `test_gui_sample[<name>]` für alle Einträge mit `Mutation.gui_sample`; Datei über `_lun_window` (aus `tests/test_main_window.py`) öffnen, prüfen, dass Partitionstabelle (`partition_table_view`) und Grafik (`disk_view.disks`) aufgebaut sind, Reiter „DevBlock“ und „Analyse“ anzeigen, Ereignisse verarbeiten, `_close` (alle Teile aus FR-009a); `sys.excepthook` während des Tests auf Liste umbiegen und am Ende leer verlangen (research R7)
- [X] T016 [US1] Jede Ausnahme oder Zeitüberschreitung aus T012/T014/T015 als Befund in `specs/025-mutationstests/research.md` (Nachtrag) notieren; Behebung in US3 (T022)

**Checkpoint**: Absturzfreiheit gezeigt bzw. alle Abstürze als Befund erfasst

---

## Phase 4: User Story 2 – Jede Abweichung steht im Analyse-Log (P1)

**Goal**: Für jede Beschädigung stimmen Schritt, Stufe und Stichwort; jeder Hinweis der Ansichten steht im Log.

**Independent Test**: `python -m pytest -q tests/test_mutations.py tests/test_analysis_log.py` grün; `assert_view_hints_in_log` wird für jeden Katalogeintrag aufgerufen.

- [X] T017 [US2] `assert_view_hints_in_log(log, sources)` in `tests/log_coverage.py` aus den Prüfungen von `test_every_hint_of_the_views_is_in_the_log` herauslösen (contracts/mutation-catalog.md); `tests/test_analysis_log.py` auf die Hilfsfunktion umstellen, die `assert any(...)`-Prüfungen der erwarteten Arten bleiben im Test
- [X] T018 [US2] `check_expected(log, sources, expected)` in `tests/mutations.py` (research R3): Stufe über `LogStep.severity` bzw. Stufe des Eintrags mit Stichwort; Stichwort in `LogStep.result` oder einem Eintrag; Meldung nennt Name, Schritt, gefundene Stufe, Ergebnis (data-model.md `Expected.severity`, `Expected.keyword`)
- [X] T019 [US2] Katalog in `tests/mutations.py` um `Expected.severity` und `Expected.keyword` je Eintrag ergänzen; wo das heutige Verhalten keinen passenden Eintrag hat, Befund notieren (T021) statt die Lücke als richtig festzuschreiben (SC-005)
- [X] T020 [US2] `test_mutation[<name>]` in `tests/test_mutations.py` um `check_expected` und `assert_view_hints_in_log` erweitern (FR-007, FR-008); `test_catalog_is_complete` verlangt ab jetzt, dass jeder Eintrag `Expected.severity` und `Expected.keyword` gesetzt hat (SC-003)
- [X] T021 [US2] Log-Befunde (fehlender Eintrag, falsche Stufe, Lücke der Abdeckungsregel) als Nachtrag in `specs/025-mutationstests/research.md` sammeln, mit Einordnung „klein → beheben“ oder „größer → offener Punkt“ (FR-010)

**Checkpoint**: Katalog vollständig mit Erwartungen; offene Befunde erfasst

---

## Phase 5: User Story 3 – Gefundene Schwächen werden behoben oder festgehalten (P2)

**Goal**: Jeder Befund ist behoben (mit Test) oder als offener Punkt eingetragen.

**Independent Test**: Kein `pytest.xfail`/`skip` in den Mutationstests; jeder Katalogeintrag mit `Expected.open_item` verweist auf einen Eintrag in `docs/OFFENE_PUNKTE.md` (`test_catalog_is_complete`).

- [X] T022 [US3] Abstürze und Hänger aus T016 in `src/cmd_partitionscout/` beheben (FR-010: immer); Ergebnis und Log-Eintrag des betroffenen Schritts ergänzen; Test in der passenden Testdatei (`tests/test_partition_table.py`, `tests/test_disk_set.py`, `tests/test_dev_block.py` oder `tests/test_dhd_analysis.py`)
- [X] T023 [US3] Befund B1 (research R4) prüfen: Stehen „nicht gespeicherte“ Bereiche der Grafik (`DiskSegment.is_unstored` in `src/cmd_partitionscout/partition_layout.py`, erzeugt von `build_disk_segments` in `src/cmd_partitionscout/disk_set.py`) im Log? Falls nicht: Eintrag je Datenträger mit nicht gespeichertem Bereich im Schritt „Datenträger anordnen“ in `src/cmd_partitionscout/analysis_log.py` ergänzen (Stichwort „nicht gespeichert“). Stufe nach Spec 013 wählen und so, dass sie zur Grafik passt: Ist der Bereich dort ein normaler Fall eines gekürzten Abbilds, Stufe Info, damit die Originale (z. B. `hinter_dateiende`) keine neuen Hinweise bekommen; wird doch Hinweis gewählt, müssen die erwarteten Hinweise der betroffenen Szenarien mitgezogen werden: Sie stehen in `test_data/real/<szenario>.expected.json` (`scenario_values.expected_hints`), erzeugt vom Testdaten-Generator aus `tools/vice_testdata/scenarios/<szenario>.toml`; das hieße TOML ändern und das Szenario mit VICE neu erzeugen (`python -m tools.vice_testdata build <szenario>`). In jedem Fall `python -m pytest -q tests/test_real_images.py` grün halten, Fachbegriff ins `GLOSSARY`, `tests/log_coverage.py` um diese Regel erweitern, Test in `tests/test_analysis_log.py`
- [X] T024 [US3] Befunde B1 (fehlende Warnung „reicht über das Dateiende“ je Laufwerk) und B2 (fehlende LUN-Datei in der Mitte der Tabelle) entscheiden: kleine Korrektur in `src/cmd_partitionscout/disk_set.py` (`available_end_blocks`) bzw. `partition_table.py` samt Log, oder offener Punkt in `docs/OFFENE_PUNKTE.md`; im zweiten Fall Katalogeinträge mit `Expected.open_item` und Kommentar „heutiger Stand“
- [X] T025 [US3] Übrige kleine Log-Befunde aus T021 in `src/cmd_partitionscout/analysis_log.py` beheben (Einträge, Stufen, `GLOSSARY`) mit Tests in `tests/test_analysis_log.py`; größere als offene Punkte in `docs/OFFENE_PUNKTE.md`
- [X] T026 [US3] Falls T022–T025 die Auswertung oder ihre Reihenfolge ändern: `MainWindow._show_disk_set` in `src/cmd_partitionscout/main_window.py`, `tools/vice_testdata/evaluate.py` und `analyse()` in `tests/test_analysis_log.py` abgleichen (FR-011); `python -m tools.vice_testdata` ist dafür nicht nötig, die eingecheckten Sollwerte bleiben gültig, wenn `tests/test_real_images.py` grün ist
- [X] T027 [US3] Katalogerwartungen nach den Behebungen nachziehen (`tests/mutations.py`), Prüfung in `test_catalog_is_complete`, dass jedes `Expected.open_item` als Text in `docs/OFFENE_PUNKTE.md` vorkommt
- [X] T028 [US3] Befunde abschließend in `specs/025-mutationstests/research.md` zusammenfassen: Beschädigung → Schwäche → behoben (Commit-Bereich/Datei) oder offener Punkt (FR-012)

**Checkpoint**: SC-005 erfüllt

---

## Phase 6: Polish & Cross-Cutting

- [X] T029 Ganze Testsuite mit `python -m pytest -q --durations=15` laufen lassen: alles grün, Mehrzeit ≤ 15 s gegenüber ca. 19 s (SC-004); bei Überschreitung Kopien verkleinern (z. B. weniger Einträge auf 32-MiB-Abbildern) statt Fälle zu streichen
- [X] T030 [P] `git status --short test_data/` leer (SC-006); kein Test schreibt nach `test_data/`
- [X] T031 [P] `docs/OFFENE_PUNKTE.md`: Punkt „Mutationstests auf Basis echter Abbilder“ abhaken (Datum, Spec 025, Anzahl Katalogeinträge und Varianten), neue Punkte aus US3 eintragen (FR-015)
- [X] T032 [P] Ablauf aus `specs/025-mutationstests/quickstart.md` einmal komplett nachvollziehen und Abweichungen in quickstart.md korrigieren

---

## Dependencies & Execution Order

- **Phase 1 → Phase 2 → US1 → US2 → US3 → Polish.**
- US2 baut auf dem Katalog aus US1 auf (T019 ergänzt T009); US3 braucht die Befunde aus T016 und T021.
- Innerhalb von Phase 2: T003–T006 nacheinander in derselben Datei; T007 parallel dazu; T008 nach T003–T007.
- Innerhalb von US1: T015 (eigene Datei) parallel zu T012–T014.

## Parallel Example

```text
Phase 1:  T001 || T002
Phase 2:  T003 → T004 → T005 → T006   ||   T007
US1:      T012 → T013 → T014          ||   T015
Polish:   T030 || T031 || T032  (nach T029)
```

## Implementation Strategy

- **MVP**: Phase 1, 2 und US1 – Absturzfreiheit für Katalog, Durchlauf und Stichprobe. Schon das liefert den größten Wert (keine Abstürze bei beschädigten Dateien) und alle Befunde zu Abstürzen.
- **Inkrement 2**: US2 – Erwartungen und Abdeckungsregel; macht Log-Lücken sichtbar.
- **Inkrement 3**: US3 – Befunde behandeln; danach Polish.
- Nach jedem Inkrement läuft die ganze Testsuite grün; Befunde, die noch nicht behandelt sind, stehen in research.md, nicht als grüne Tests mit falscher Erwartung.
