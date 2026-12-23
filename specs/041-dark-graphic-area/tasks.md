---

description: "Aufgaben für Spec 041 – Dunkler Grafikbereich"
---

# Tasks: Dunkler Grafikbereich

**Input**: Design documents from `/specs/041-dark-graphic-area/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R7), data-model.md, contracts/graphic-colors.md, quickstart.md

**Tests**: verlangt durch FR-017; Tests einer Story stehen vor ihrer Umsetzung und müssen zuerst scheitern.

**Organization**: Phase 2 baut um, ohne dass sich etwas Sichtbares ändert; danach folgen die User Stories.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: parallel möglich (andere Dateien, keine offene Abhängigkeit)
- **[Story]**: zugehörige User Story

---

## Phase 1: Setup

**Purpose**: Heutigen hellen Stand festhalten, vor jeder Codeänderung (R6)

- [X] T001 Hilfsskript außerhalb des Repos (Scratchpad) schreiben, das mit Plattform `offscreen` Referenzbilder von `DiskView` und Legende speichert und vergleicht: leer; alle vier Sonderbereiche; alle Partitionstypen; abgeschnittene und teilweise betroffene Partitionen; Balken ohne Blöcke; Hinweise beider Arten; Marker; dazu je ein Bild mit Auswahl, Markierung und Umrandung. Mit dem unveränderten Code aus `src/cmd_partitionscout/` ausführen und prüfen, dass ein zweiter Lauf bildgleich ist

---

## Phase 2: Foundational (Umbau ohne sichtbare Änderung)

**Purpose**: Farben an einem Ort, keine Stylesheets im Grafikbereich

**⚠️ CRITICAL**: Blockiert alle User Stories

- [X] T002 [P] Test in `tests/test_graphic_colors.py`: `LIGHT` hat genau die hellen Werte aus `contracts/graphic-colors.md` (als Literale); alle Felder erfüllen die Regel zu `GraphicColors` in `data-model.md`; das Modul importiert kein Qt
- [X] T003 `src/cmd_partitionscout/graphic_colors.py` anlegen: unveränderliche Klasse `GraphicColors` mit allen Feldern aus `contracts/graphic-colors.md` (Pflichtfelder und Farbform nach `data-model.md`, `GraphicColors`), dazu nur `LIGHT`
- [X] T004 `src/cmd_partitionscout/partition_layout.py`: Farben der Sonderbereiche durch `LIGHT` ersetzen; `segment_color` und `segment_strip_color` erhalten `colors=LIGHT`; Füllung und Leiste der Legende je Beschriftung aus einem Farbsatz liefern. `PARTITION_TYPE_COLORS` und `UNKNOWN_TYPE_COLOR` bleiben. `tests/test_partition_layout.py` anpassen, ohne die geprüften Werte zu ändern
- [X] T005 `src/cmd_partitionscout/partition_bar.py`: `PartitionBarWidget`, Schraffuren und `PartitionLegendWidget` erhalten ihre Farben beim Zeichnen aus einem Farbsatz (vorerst `LIGHT`), auch Warnrand, Umrandung und Blockrand. `tests/test_partition_bar.py` auf die neuen Namen umstellen
- [X] T006 `src/cmd_partitionscout/disk_view.py`: Stylesheets von `DiskInformationFrame`, `DiskPlaceholderWidget`, Marker und Beschriftungen durch `paintEvent`, Palette und Schriftart ersetzen (R3); das markierte Infofeld erhält 2 px Innenrand; `CmdHdMarker.color` in `src/cmd_partitionscout/disk_model.py` entfernen
- [X] T007 Stylesheet-Prüfungen in `tests/test_disk_view.py` (Markierung, Hinweise, Infofeld, Platzhalter) und `tests/test_partition_bar.py` (Tooltip-Schutz aus Spec 011) durch Prüfungen an Pixeln und Palette ersetzen; neuer Test: kein Widget unter `DiskView` hat ein Stylesheet
- [X] T008 Referenzbilder aus T001 vergleichen (0 abweichende Pixel) und `python -m tools.check` ausführen

**Checkpoint**: Heller Modus pixelgleich, alle Tests grün

---

## Phase 3: User Story 1 - Grafikbereich passt zum dunklen System (Priority: P1) 🎯 MVP

**Goal**: Bei dunklem System ist der Grafikbereich dunkel, auch leer

**Independent Test**: Mit dunkler Palette starten, leeren Bereich und ein geöffnetes Abbild ansehen

### Tests for User Story 1

- [X] T009 [P] [US1] In `tests/test_disk_view.py` `test_rows_stay_light_with_a_dark_system_palette` ersetzen: bei dunkler Anwendungspalette sind leerer Bereich, Zeilen, Infofeld, Partitionskörper und leerer Balken dunkel (Pixel), die vier Beschriftungen des Infofelds hell auf dunkel. Derselbe Lesbarkeitstest läuft auch mit heller Palette (Schutz aus Spec 040)
- [X] T010 [P] [US1] In `tests/test_partition_bar.py`: bei dunkler Palette haben die Leisten aller Partitionstypen unverändert `PARTITION_TYPE_COLORS`, der Körper ist `DARK.partition_body`

### Implementation for User Story 1

- [X] T011 [US1] `DARK` mit allen Werten aus `contracts/graphic-colors.md` und `graphic_colors(dark)` in `src/cmd_partitionscout/graphic_colors.py` ergänzen (Regeln nach `data-model.md`, `GraphicColors`)
- [X] T012 [US1] `src/cmd_partitionscout/disk_view.py`: `light_palette` durch eine Palette je Farbsatz ersetzen, aufgebaut aus einer leeren `QPalette()` mit nur den eigenen Rollen (R4); Auswahl über `is_dark` der Palette von `DiskView`; Infofeld, Platzhalter, Marker, Trennlinie und Hinweise nutzen den gewählten Farbsatz
- [X] T013 [US1] `src/cmd_partitionscout/partition_bar.py`: Balken wählt den Farbsatz beim Zeichnen über `is_dark(self.palette())`

**Checkpoint**: Dunkler Grafikbereich beim Start und mit Datei

---

## Phase 4: User Story 2 - Alle Kennzeichnungen bleiben im Dunkeln erkennbar (Priority: P1)

**Goal**: Sonderbereiche, Warnungen, Marker, Auswahl und Legende sind im Dunkeln eindeutig

**Independent Test**: Kontrasttests und Vergleich der Legende mit den Blöcken bei dunkler Palette

### Tests for User Story 2

- [X] T014 [P] [US2] In `tests/test_graphic_colors.py`: Kontrastrechnung nach WCAG und je ein Test pro Zeile der Kontrasttabelle in `contracts/graphic-colors.md` gegen `DARK` mit den Grenzen aus FR-010 und FR-011; dazu: die vier Schraffuren unterscheiden sich in Farbe oder Richtung
- [X] T015 [US2] In `tests/test_partition_bar.py` bei dunkler Palette: Leiste, Füllung und Schraffur aller vier Sonderbereiche, Teilschraffur einer Partition, Warnrand, Umrandung und Auswahl; Legendenkästchen haben dieselben Farben wie die Blöcke, der Legendentext hat die Textfarbe des Systems
- [X] T016 [US2] In `tests/test_disk_view.py` bei dunkler Palette: Warnung und neutraler Hinweis in `DARK.warning_note` und `DARK.neutral_note`, Marker in `DARK.marker`, Rahmen der Markierung in der Hervorhebungsfarbe, Laufwerkssymbol sichtbar

### Implementation for User Story 2

- [X] T017 [US2] `PartitionLegendWidget` in `src/cmd_partitionscout/partition_bar.py` wählt den Farbsatz wie der Balken über `is_dark(self.palette())`
- [X] T018 [US2] Funde aus T014 bis T016 beheben; ändert sich ein Farbwert, `src/cmd_partitionscout/graphic_colors.py` und `contracts/graphic-colors.md` gemeinsam ändern

**Checkpoint**: Dunkler Modus vollständig und lesbar

---

## Phase 5: User Story 3 - Wechsel im laufenden Betrieb (Priority: P2)

**Goal**: Umstellen ohne Neustart, der Zustand bleibt

**Independent Test**: Palette der laufenden Anwendung hin und zurück wechseln

### Tests for User Story 3

- [X] T019 [P] [US3] In `tests/test_disk_view.py`: hell → dunkel → hell und umgekehrt, leer und mit Datenträgern; das Bild nach der Rückkehr ist gleich dem ersten; Zeilenobjekte, `selected_key`, `marked_disk_index`, `deleted_ranges` und Scrollposition bleiben; eine geänderte Hervorhebungsfarbe erreicht Balken und Infofeld; nach dem Wechsel gesetzte Datenträger erscheinen im neuen Design
- [X] T020 [P] [US3] In `tests/test_main_window.py`: Wechsel mit geöffneter Datei wertet sie nicht neu aus, lässt Aufteilung des Fensters und Analyse-Log gleich und stellt Legende und Grafikbereich gemeinsam mit den Tabellen um

### Implementation for User Story 3

- [X] T021 [US3] `DiskView.changeEvent` in `src/cmd_partitionscout/disk_view.py`: bei `PaletteChange` Palette des Zeilenbehälters und Farben der Hinweise neu setzen, ohne Zeilen neu zu bauen (R4); Ereignisse während des Konstruktors abfangen

**Checkpoint**: Alle User Stories fertig

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T022 Referenzbilder aus T001 erneut vergleichen (SC-003), `python -m tools.check` ausführen und prüfen, dass `tests/snapshots/` unverändert ist (FR-016)
- [X] T023 [P] `docs/SPEC_ABDECKUNG.md`: Abschnitt 041 ergänzen; im Abschnitt 020 FR-017 als abgelöst durch 041 eintragen und umbenannte Tests nachziehen
- [X] T024 [P] `specs/020-grafik-windows-stil/spec.md`: Hinweis, dass Spec 041 FR-017 ablöst und für den dunklen Modus eigene Farben festlegt
- [X] T025 Bilder des dunklen Modus aus dem Skript von T001 erzeugen und dem Entwickler zur Beurteilung der Farbwerte zeigen
- [X] T026 Handtest durch den Entwickler nach `quickstart.md` unter Linux und Windows 11 (SC-005); Farbwünsche nur in `DARK` umsetzen, danach T022 wiederholen – Linux (XFCE) bestanden am 23.12.2026, keine Farbwünsche für dunkel, im hellen Modus `unused_hatch` auf `#6c6c6c` abgedunkelt; Windows 11 (x64) bestanden am 23.12.2026
- [X] T027 Nach dem Handtest den Punkt „Dunkler Grafikbereich“ in `docs/OFFENE_PUNKTE.md` abhaken und den Status in `specs/041-dark-graphic-area/spec.md` setzen

---

## Dependencies & Execution Order

- **Phase 1** vor jeder Codeänderung; **Phase 2** blockiert alles Weitere (T002 → T003 → T004 → T005 → T006 → T007 → T008).
- **US1** nach Phase 2. **US2** braucht `DARK` aus T011 und die Auswahl aus T012 und T013. **US3** braucht US1; die Prüfung der Legende in T020 braucht T017.
- **Phase 6** nach allen Stories; T026 braucht den Entwickler, T027 folgt danach.

### Parallel Opportunities

- US1: T009 und T010 (verschiedene Testdateien)
- US2: T014 parallel zu T015 oder T016
- US3: T019 und T020
- Abschluss: T023 und T024

## Implementation Strategy

### MVP

Phase 1 bis 4: US1 und US2 sind beide P1 und gehören zusammen, denn ein dunkler Bereich mit heller Legende wäre kein auslieferbarer Stand.

### Incremental Delivery

1. Phase 1 und 2: Umbau, hell nachweislich unverändert
2. US1 und US2: dunkler Modus beim Start
3. US3: Wechsel im laufenden Betrieb
4. Handtest und Abschluss

## Notes

- Kommentare und Namen im Code englisch, Dokumente deutsch.
- Commits nur auf ausdrücklichen Wunsch des Entwicklers.
- Analyse-Log geprüft: keine Aufgabe nötig (R7), abgesichert durch T020 und T022.
