---

description: "Task list for Mutationstests am Code"
---

# Tasks: Mutationstests am Code

**Input**: Design documents from `/specs/030-mutationstests-code/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/mutation-command.md, quickstart.md

**Tests**: verlangt. Das Feature besteht im Kern aus Tests (FR-006). Dazu kommen Tests für das Skript und die Ausnahmeregeln (FR-005, FR-007).

**Organization**: Phase 1 und 2 richten mutmut ein und machen die Zählung verlässlich (research R3). US1 liefert den einen Befehl mit Zusammenfassung. US3 legt die Regel für Ausnahmen fest. Sie wird hier vor US2 umgesetzt, weil US2 Ausnahmen braucht. US2 tötet die Überlebenden Modul für Modul.

**Analyse-Log**: nicht betroffen (research R10). Jede Aufgabe, die einen echten Fehler in `src/` behebt, prüft das nach CLAUDE.md erneut (T029).

**Befehle**: Python ist `.venv/bin/python`. Ein Lauf für ein Modul: `.venv/bin/python -m tools.mutation "cmd_partitionscout.<modul>*"`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: parallel ausführbar (andere Datei, keine offene Abhängigkeit)
- **[Story]**: zugehörige User Story (US1–US3)

---

## Phase 1: Setup

- [X] T001 Ausgangslage festhalten: `time .venv/bin/python -m tools.check` laufen lassen, Zahl der Tests und Laufzeit als Abschnitt „Ausgangslage Testsuite“ in specs/030-mutationstests-code/research.md notieren (Vergleich für SC-005)
- [X] T002 `mutmut>=3.10,<3.11` unter `[project.optional-dependencies] dev` in pyproject.toml eintragen, mit englischem Kommentar wie bei ruff (neue Versionen bringen neue Mutanten). In die aktive `.venv` mit `pip install -e ".[dev]" -c requirements-lock.txt` installieren (research R1)
- [X] T003 requirements-lock.txt ergänzen: mutmut 3.10.0 und alle neu hinzugekommenen transitiven Pakete mit genauer Version (in einer frischen venv aus `pip freeze` ermitteln, bestehende Versionen unverändert lassen). Danach `.venv/bin/python -m pytest tests/test_requirements_lock.py -q` grün (FR-001)
- [X] T004 [P] `mutants/` in .gitignore aufnehmen und in pyproject.toml unter `[tool.ruff] extend-exclude` ergänzen (FR-004)
- [X] T005 `[tool.mutmut]` in pyproject.toml anlegen, genau wie in research R2 (source_paths, only_mutate mit den drei Modulen, also_copy, pytest_add_cli_args_test_selection mit dem `--deselect`), mit englischen Kommentaren zur Begründung von `also_copy` und `--deselect` (FR-002, FR-012)

---

## Phase 2: Foundational (blockiert US1–US3)

**Zweck**: Die Zählung wird verlässlich, und der Platzbedarf bleibt klein (research R3). Ohne diese Phase zählen Mutanten fälschlich als getötet.

### Tests

- [X] T006 [P] Test für `copy_sparse` in tests/test_real_images.py: Kopie eines echten Abbilds (`klein`) ist byte-gleich, gleich groß und belegt weniger Blöcke als die Dateigröße (`st_blocks * 512 < st_size`, unter Windows nur Inhalt und Größe prüfen); Ziel im selben Ordner wie `test_data/` wird abgelehnt wie bei `unpack`
- [X] T007 [P] Tests für die mutmut-Hooks in tests/test_conftest_mutmut.py (neu, mit `pytester` oder durch direkten Aufruf der Hook-Funktionen mit Ersatzobjekten): ohne `MUTANT_UNDER_TEST` bleiben `basetemp` und `tmp_path` unverändert; mit gesetzter Variable bekommt die Sitzung einen eigenen `basetemp` mit Präfix `mutant-`, der am Sitzungsende gelöscht ist, und `tmp_path` eines Tests ist nach dem Test gelöscht; ein ausdrücklich angegebener `--basetemp` wird nie gelöscht

### Umsetzung

- [X] T008 `copy_sparse(source, target) -> Path` in tests/real_images.py ergänzen (nutzt `_write_sparse`, Kopf-Docstring englisch, prüft wie `unpack`, dass das Ziel nicht unter `test_data/` liegt) (research R3, Punkt 4)
- [X] T009 Echte Abbilder sparse kopieren: `shutil.copyfile` in den Fixtures `real_dhd_alone` und `real_set_copy` in tests/conftest.py, in `prepare` in tests/mutations.py sowie `write_bytes(read_bytes())` und `shutil.copyfile` in tests/test_mutations.py durch `real_images.copy_sparse` ersetzen; ungenutzte `shutil`-Importe entfernen
- [X] T010 In tests/conftest.py `pytest_configure`, `pytest_unconfigure` und die autouse-Fixture zum Löschen von `tmp_path` umsetzen, genau wie in research R3 Punkt 1–3 (Pfad vor `yield` holen, nur bei gesetztem `MUTANT_UNDER_TEST`, nur selbst angelegte `mutant-`-Ordner löschen), Docstrings englisch
- [X] T011 Prüfen: `.venv/bin/python -m tools.check` grün; Testzahl und Laufzeit mit T001 vergleichen. Dann `rm -rf mutants` und `.venv/bin/python -m mutmut run` vollständig laufen lassen und den Platz in `/tmp` dabei beobachten. Erwartet: Ergebnis wie research R6 (397 Überlebende, ±wenige durch T008–T010) und keine „segfault“/„suspicious“. Abweichungen in research.md R6 nachtragen

**Checkpoint**: Zählung verlässlich, Ausgangslage bestätigt.

---

## Phase 3: User Story 1 – Mutationslauf mit einem Befehl (P1) 🎯 MVP

**Goal**: `python -m tools.mutation` startet den Lauf und zeigt je Modul die Zahlen und die nicht getöteten Mutanten; Exit-Code 0 nur ohne Überlebende (contracts/mutation-command.md).

**Independent Test**: quickstart.md Abschnitt 1–3.

### Tests

- [X] T012 [P] [US1] Tests in tests/test_mutation_tool.py (neu) nach dem Vorbild von tests/test_check.py, ohne echten mutmut-Lauf (Ersatz für den Aufruf, Meta-Dateien in `tmp_path`): Zuordnung jedes Status zu den Spalten und zur Wertung nach data-model.md „Status und Wertung“ (Mutant.Status); Zählung je Modul aus `exit_code_by_key` (Mutant.Modul aus dem Namen, Mutant.Exit-Code `null` → ungeprüft); Spalte „ausgenommen“ = Zahl der Zeilen mit `pragma: no mutate` je Modul (data-model.md Ausnahme, Zählung); Exit-Code 0 nur ohne überlebt/ohne Test/verdächtig/ungeprüft, Zeitüberschreitung zählt als Erfolg; Abbruch von mutmut mit Code ≠ 0 → derselbe Code, Meldung `mutmut ist abgebrochen (Exit-Code N).`, keine Zusammenfassung; Muster werden unverändert an `mutmut run` übergeben; Ausgabe enthält Tabelle, Summenzeile und den Hinweis auf `mutmut show`
- [X] T013 [P] [US1] Test in tests/test_mutation_tool.py: `python -m tools.check` ruft mutmut nicht auf (`checks()` in tools/check.py enthält keinen mutmut-Befehl) (FR-003)

### Umsetzung

- [X] T014 [US1] tools/mutation.py (neu) nach contracts/mutation-command.md und research R9: `python -m mutmut run [MUSTER]` mit `sys.executable` im Projektordner, Meta-Dateien unter `mutants/src/` lesen, Status über `mutmut.stats.status_by_exit_code`, Tabelle und Liste der nicht getöteten Mutanten ausgeben (Texte deutsch), Exit-Code wie im Contract. Aufbau wie tools/check.py (injizierbarer `run` und `out` für die Tests), Modul-Docstring englisch mit Aufrufbeispiel
- [X] T015 [US1] `tools/mutation.py` in pyproject.toml unter `[tool.mypy] files` aufnehmen; `.venv/bin/python -m tools.check` grün
- [X] T016 [US1] Probelauf nach quickstart.md Abschnitt 1–3: `.venv/bin/python -m tools.mutation "cmd_partitionscout.partition_table*"` zeigt die Tabelle und Exit-Code 1 (Überlebende vorhanden); `git status --short` ohne Änderungen durch den Lauf; `git check-ignore mutants` gibt `mutants` aus

**Checkpoint**: Der Lauf ist mit einem Befehl möglich und zeigt die Lücken.

---

## Phase 4: User Story 3 – Äquivalente Mutanten begründet ausnehmen (P2)

**Goal**: Regel und Prüfung für Ausnahmen stehen, bevor US2 die ersten Ausnahmen setzt (research R8).

**Independent Test**: quickstart.md Abschnitt 4.

- [X] T017 [P] [US3] Test in tests/test_mutation_tool.py: Für jede Datei aus `[tool.mutmut] only_mutate` (aus pyproject.toml gelesen) hat jede Zeile mit `pragma: no mutate` die Form `# pragma: no mutate (equivalent: <nicht leer>)` und keine Block- oder Bereichsform (data-model.md Ausnahme.Form, Ausnahme.Begründung, Ausnahme.Verboten). Zusätzlich ein Test der Prüffunktion mit Beispieltexten (gültig, ohne Begründung, `block`, `start`)
- [X] T018 [US3] Prüffunktion für T017 in tools/mutation.py ergänzen und von der Zählung „ausgenommen“ (T014) mitnutzen lassen, damit Regel und Zählung dieselbe Erkennung haben

**Checkpoint**: Ausnahmen sind nur mit Begründung möglich und werden gezählt.

---

## Phase 5: User Story 2 – Überlebende Mutanten töten (P1)

**Goal**: In allen drei Modulen überlebt kein Mutant mehr, außer begründet ausgenommenen (SC-001, FR-006).

**Independent Test**: `.venv/bin/python -m tools.mutation` endet mit Exit-Code 0.

**Vorgehen je Überlebendem** (gilt für T021–T028): Mit `mutmut show <Name>` ansehen. Ändert der Mutant etwas, das Anwender, Log oder ein Ergebnisobjekt zeigt, kommt ein Test mit fachlicher Erwartung dazu, am liebsten an einem echten Abbild aus `test_data/real/` oder an den synthetischen Abbildern aus tests/lun_fixtures.py. Ist er nachweislich äquivalent, kommt eine Ausnahme nach T017 dazu, Richtwert höchstens 5 % je Modul (SC-002). Zeigt er einen echten Fehler, folgt T029. Danach das Modul erneut laufen lassen, bis es keine Überlebenden mehr hat.

### Grundlage

- [X] T019 [P] [US2] tests/snapshots.py (neu): `assert_matches_snapshot(name, data)` nach data-model.md Vergleichsdatei (Vergleichsdatei.Name, Vergleichsdatei.Inhalt, Vergleichsdatei.Neu schreiben): JSON mit `indent=2`, `sort_keys=True`, `ensure_ascii=False`, `\n` am Ende; fehlt die Datei oder ist `CMD_PS_UPDATE_SNAPSHOTS=1` gesetzt, wird sie geschrieben und der Test schlägt mit Dateinamen fehl. Tests dafür in tests/test_snapshots.py (neu): Gleichheit grün, Abweichung rot mit Diff in der Meldung, fehlende Datei wird geschrieben und rot, Schreiben bei gesetzter Variable
- [X] T020 [US2] `DevBlock.byte` aus src/cmd_partitionscout/dev_block.py entfernen (research R11). Prüfen, dass nichts es aufruft (`grep -rn "\.byte(" src tests tools`), `tools.check` grün

### partition_table.py (56 Überlebende, research R6)

- [X] T021 [P] [US2] Überlebende in `decode_petascii`, `entry_decision`, `find_partition_table_location` und `_read_next_sector_offset` mit Tests in tests/test_partition_table.py töten: u. a. Namen mit `$00`- und `$A0`-Auffüllung in beliebiger Reihenfolge, Grenzwerte jedes Vergleichs in `entry_decision` (genau an der Grenze und eins daneben), Lage der Tabelle bei den Grenzwerten der Signatursuche, Verkettungszeiger an den Grenzen
- [X] T022 [US2] Überlebende in `read_partition_table` mit Tests in tests/test_partition_table.py töten: alle Felder der Ergebnisobjekte (Eintrag, Status, Hinweistexte mit `==`) für mindestens ein echtes Abbild mit Folgesektoren (`folgesektoren`) und eines mit Resten (`geloescht`), wo sinnvoll als Vergleichsdatei `partition_table-<szenario>` über tests/snapshots.py; Abbruchfälle mit genauer Meldung. Danach `python -m tools.mutation "cmd_partitionscout.partition_table*"` mit Exit-Code 0

### disk_set.py (87 Überlebende)

- [X] T023 [P] [US2] Überlebende in `deleted_ranges`, `split_partitions`, `partition_placements` und `build_disk_segments` mit Tests in tests/test_disk_set.py töten: vollständige Ergebnisobjekte statt einzelner Felder vergleichen (z. B. `PartitionEntry` des Stellvertreters in `deleted_ranges` nicht nur über die Bereiche), Grenzfälle mit Größe 0 und 1, Partition genau an der Grenze zweier Datenträger und eins daneben
- [X] T024 [US2] Überlebende in `build_disk_layouts`, `read_drive_map`, `available_end_blocks`, `lun_suffix_letter`, `find_lun_files` und `_outside_drive_map` mit Tests in tests/test_disk_set.py töten: alle `DiskNote`-Texte und -Stufen für die LUN-Szenarien (`luns_grenze`, `luns_entfernt`, `viele_luns`, `luns_loeschen`) als Vergleichsdatei `disk_set-<szenario>`, Grenzfälle der Dateigröße (Vielfaches von 512 und eins daneben), Groß-/Kleinschreibung der LUN-Endungen. Danach `python -m tools.mutation "cmd_partitionscout.disk_set*"` mit Exit-Code 0

### dev_block.py (254 Überlebende)

- [X] T025 [P] [US2] Vergleichsdateien `dev_block-<szenario>` in tests/test_dev_block.py für `summary_fields`, `_parameter_fields` (über die öffentliche Schnittstelle) und `build_drive_rows`: alle Felder mit Name, Wert, Tooltip und übrigen Attributen für mindestens `klein`, `alle_typen`, `altes_system` und ein LUN-Szenario. Damit sollten die Text-Überlebenden (research R6) fallen
- [X] T026 [US2] Überlebende in `_os_entry` mit Tests in tests/test_dev_block.py töten: jeden Zweig der Auswahl (bekannte und unbekannte Werte, Grenzwerte), sodass jede Zeile der Tabelle mindestens einmal mit genauer Erwartung geprüft ist
- [X] T027 [US2] Übrige Überlebende in `_host_mask`, `_ascii`, `_slots`, `DevBlockField.__post_init__`, `_join`, `parse_dev_block` und `read_config_block` mit Tests in tests/test_dev_block.py töten (Bitmasken je Bit, Zeichen an den Grenzen des ASCII-Bereichs, Slot-Grenzen, Prüfungen in `__post_init__` mit genauer Fehlermeldung, zu kurze Datei)
- [X] T028 [US2] `python -m tools.mutation "cmd_partitionscout.dev_block*"` mit Exit-Code 0; Restfälle nach dem Vorgehen oben erledigen

### Befunde

- [X] T029 [US2] Für jeden echten Fehler, den ein Überlebender zeigt: kleiner Fix mit Test in src/cmd_partitionscout/ und Prüfung nach CLAUDE.md „Analyse-Log“ (Log-Eintrag, `GLOSSARY`, tests/test_analysis_log.py), oder Eintrag als offener Punkt in docs/OFFENE_PUNKTE.md (FR-008). Liste der Befunde in specs/030-mutationstests-code/research.md als Abschnitt „Befunde“ (auch wenn leer)

### Gegenprobe

- [X] T030 [US2] Gegenprobe nach quickstart.md Abschnitt 6: je Modul 10 zufällig gewählte getötete Mutanten (fester Seed, Namen notieren) in einem Wegwerf-Klon des Repositorys (im Scratch-Ordner, nicht im Projektordner) mit `mutmut apply` einbauen und `python -m pytest -q -x` starten; jede Suite muss rot sein. Ergebnis in research.md R3 nachtragen

**Checkpoint**: Kein Überlebender, Zählung bestätigt.

---

## Phase 6: Polish & Cross-Cutting

- [X] T031 Vollständiger Lauf: `rm -rf mutants && time .venv/bin/python -m tools.mutation`; Exit-Code 0, Laufzeit ≤ 30 min (SC-004), Zahlen je Modul notieren, Anteil der Ausnahmen je Modul ≤ 5 % (SC-002); `git status --short` zeigt nur eigene Änderungen (SC-006)
- [X] T032 [P] docs/MUTATIONSTESTS.md (neu, deutsch) nach FR-009: Zweck und Abgrenzung zu Spec 025, Aufruf, Lesen der Tabelle, Überlebende ansehen (`mutmut show`, `mutmut browse`), Vorgehen je Überlebendem (wie in Phase 5), Ausnahmen mit Format und 5-%-Richtwert, Vergleichsdateien neu schreiben (`CMD_PS_UPDATE_SNAPSHOTS=1`, Diff prüfen), Neubeginn mit `rm -rf mutants`, Laufzeit aus T031, Hinweis zu Windows (`spawn`, langsamer, nicht ausprobiert), warum die Tests unter mutmut eigene Temp-Ordner bekommen (research R3)
- [X] T033 [P] README.md: im Abschnitt zur Entwicklung einen Satz mit Verweis auf docs/MUTATIONSTESTS.md
- [X] T034 docs/OFFENE_PUNKTE.md: Punkt „Mutationstests am Code“ abhaken mit Datum, Verweis auf `specs/030-mutationstests-code/`, Zahl der neuen Tests, Ergebnis aus T031 (getötet, ausgenommen, Laufzeit) und Liste der Befunde aus T029 (FR-010)
- [X] T035 [P] docs/SPEC_ABDECKUNG.md: Stand und Testzahl im Kopf nachführen (FR-010)
- [X] T036 Abschluss: `time .venv/bin/python -m tools.check` grün, höchstens 5 s langsamer als T001 (SC-005); Status in specs/030-mutationstests-code/spec.md auf „Implemented“; alle Aufgaben in dieser Datei abgehakt

---

## Dependencies & Execution Order

- **Phase 1** → **Phase 2** → **Phase 3 (US1)** → **Phase 4 (US3)** → **Phase 5 (US2)** → **Phase 6**.
- US3 steht vor US2, obwohl sie P2 ist: US2 setzt Ausnahmen, die T017/T018 prüfen und zählen.
- In Phase 5: T019 vor T022, T024, T025 (Vergleichsdateien). T020 vor T025–T028. Die drei Modulblöcke sind unabhängig voneinander, laufen wegen der Laufzeit aber am besten nacheinander. T029 begleitet alle, T030 nach T028.
- T031 vor T032 und T034 (Zahlen).

## Parallel Opportunities

- Phase 1: T004 parallel zu T002/T003.
- Phase 2: T006 und T007 parallel (verschiedene Dateien).
- US1: T012 und T013 parallel; T014 danach.
- US2: T019 parallel zu T020; T021, T023 und T025 jeweils am Anfang ihres Modulblocks in verschiedenen Testdateien.
- Phase 6: T032, T033, T035 parallel.

## Implementation Strategy

- **MVP**: Phase 1–3. Danach gibt es den Lauf mit einem Befehl und eine verlässliche Liste der Lücken, auch ohne geschlossene Lücken.
- **Inkrement**: US3, dann US2 Modul für Modul in der Reihenfolge `partition_table.py` → `disk_set.py` → `dev_block.py`. `disk_set.py` steht vor `dev_block.py`, weil das Aufteilen von `build_disk_layouts` (nächster offener Punkt) gerade dort Absicherung braucht.
- Nach jedem Modul: `python -m tools.check` grün halten.
