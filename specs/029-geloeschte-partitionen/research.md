# Research: Reste gelöschter Partitionen sichtbar machen (Spec 029)

Grundlage: Code-Stand nach Spec 028 und die echten Abbilder unter `test_data/real/`.

## R1 – Woran ein Rest erkannt wird

**Befund**: In allen 18 echten Abbildern sind unbenutzte Einträge der Partitionstabelle ab dem Typ-Byte (Bytes 2–31) vollständig null. Bei gelöschten Einträgen ist nur Byte 2 (Typ) `00`, Name (Bytes 5–20), Start (21–23) und Größe (30–31) stehen noch da:

| Abbild | Nr. | Name | Start | Größe |
|---|---|---|---|---|
| `geloescht` | 3 | DRITTE | 870 | 1600 |
| `geloescht` | 5 | LETZTE | 3153 | 342 |
| `folgesektoren` | 10 | ZEHN | 1212 | 128 |
| `folgesektoren` | 17 | SIEBZEHN | 1212 | 342 |
| `folgesektoren` | 18 | ACHTZEHN | 1212 | 128 |
| `folgesektoren` | 20 | ZWANZIG | 1212 | 1600 |
| `luns_loeschen` | 1 | GRENZE | 528 | 8192 |

Die Bytes 0–1 eines Eintrags gehören in Eintrag 0 zur Sektorverkettung. In allen übrigen Einträgen und an den anderen Stellen sind sie immer null.

**Decision**: Ein Eintrag mit Typ-Byte `00` ist ein **Rest**, wenn der Name (Bytes 5–20) ein Byte außer `$00` und `$A0` enthält oder der Start (21–23) bzw. die Größe (30–31) ungleich null ist. Sonst ist er **leer**. Nachtrag aus der Umsetzung (T002): Ein Name nur aus `$A0`-Füllbytes zählt nicht, weil ein solcher Eintrag mit Start 0 und Größe 0 keine Information trägt (die bestehenden Tests bauen leere Einträge genau so). Die Entscheidung ist ein neuer Fall `ENTRY_DELETED` in `entry_decision` (`partition_table.py`).

**Rationale**: `entry_decision` ist schon die gemeinsame Regel für Parser und Analyse-Log (Spec 017). Mit einem neuen Fall dort können Tabelle und Log nicht auseinanderlaufen. Bytes 3–4 und 24–29 (reservierte bzw. unbekannte Felder) zählen nicht mit, damit zufällige Bytes dort keinen Rest „erfinden“ (Spec-Edge-Case).

**Alternatives considered**: Alle Bytes 2–31 prüfen. Das wurde verworfen, weil es Reste aus Bytes ableiten würde, die für den Nutzer nichts bedeuten. Nur den Namen prüfen wurde ebenfalls verworfen, weil ein Rest ohne Namen, aber mit Start und Größe weiter nützlich ist.

## R2 – Wo die Reste im Ergebnis stehen

**Decision**: `PartitionTableResult` bekommt ein neues Feld `deleted: tuple[DeletedEntry, ...]` (Standard leer). `read_partition_table` füllt es in derselben Schleife wie `partitions`, in Tabellenreihenfolge (also nach Nummer). Bei Abbruch (`stopped(...)`) bleibt `deleted` leer. Das gilt wie bei `partitions`: Die Anwendung zeigt bei fehlerhafter Tabelle nichts an.

`DeletedEntry` ist ein neuer, eingefrorener Datentyp in `partition_model.py` (Felder siehe data-model.md). Er ist ausdrücklich **kein** `PartitionEntry` und hat keine `partition_id` aus dem `PartitionIdGenerator`.

**Rationale**:
- Getrennte Felder garantieren FR-002. `overlapping_pairs`, `split_partitions`, `partition_placements`, `volume_info` und alle Zählungen arbeiten weiter nur auf `partitions` und sehen Reste nie.
- Die `partition_id`s echter Partitionen bleiben unverändert. Sie werden fortlaufend vergeben, und Tests und Sprungziele hängen daran.
- `build_open_log` bekommt das Ergebnis schon heute als Ganzes. `MainWindow._show_disk_set`, `tools/vice_testdata/evaluate.py` und `analyse()` müssen ihre Aufrufe deshalb nicht ändern (R7).

**Alternatives considered**: Reste als `PartitionEntry` mit Kennzeichen `deleted=True` führen. Das wurde verworfen: Jede bestehende Stelle, die `partitions` durchläuft, müsste sie ausfiltern, und eine vergessene Stelle bricht FR-002.

## R3 – Kennung eines Rests für Auswahl und Sprungziel

**Decision**: Ein Rest wird über seine **Nummer** (Platz in der Tabelle) gekennzeichnet. Sie ist eindeutig, weil jeder Platz höchstens einen Eintrag hat. Neue Sprungziel-Art im Analyse-Log: `TARGET_DELETED = "deleted"` mit `value = Nummer`. In der Tabellenansicht trägt jede Zeile in `Qt.UserRole` weiter die `partition_id` (echte Partition) bzw. `None` (Rest). Die Nummer des Rests steht in einer eigenen Rolle (`DELETED_ROLE = Qt.UserRole + 1`).

**Rationale**: Ein eigener Zieltyp verhindert Verwechslungen zwischen `partition_id` 3 und Rest Nummer 3. `selected_partition_id()` und `row_for_partition_id()` bleiben für echte Partitionen unverändert.

**Alternatives considered**: Negative IDs für Reste. Das wurde verworfen, weil es eine versteckte Konvention wäre und leicht zu verwechseln ist.

## R4 – Darstellung in der Partitionstabelle

**Decision**: `PartitionTableView.set_partitions(partitions, volume_info, deleted=())` hängt hinter den echten Partitionen (Reihenfolge wie bisher nach `order`) je Rest eine Zeile an, nach Nummer sortiert:

| Spalte | Wert |
|---|---|
| Volume | `–` |
| Layout | `–` |
| Partitions-ID | Nummer |
| Name | Name (leer → `–`) |
| Typ | `gelöscht` |
| Startposition | früherer Start |
| Größe | Größe |
| Systempartition | `–` |

Die Zeilen werden kursiv und in der gedämpften Textfarbe der Palette (`QPalette.ColorRole.PlaceholderText`) gesetzt. Der Tooltip der Zeile lautet: „Rest einer gelöschten Partition: Das Typ-Byte ist $00, Name, Start und Größe stehen noch in der Partitionstabelle.“

Neues Signal `deleted_entry_selected = Signal(object)` (Nummer oder `None`). Bei Auswahl einer Rest-Zeile sendet die Tabelle `partition_selected(None)` und `deleted_entry_selected(nummer)`, bei einer echten Partition `deleted_entry_selected(None)`. Neue Methoden: `row_for_deleted_number(n)` und `select_deleted_number(n)`.

**Rationale**: Die Spalten bleiben dieselben, eine neue Spalte „Status“ würde jede echte Zeile mit „vorhanden“ füllen. Kursiv und gedämpft erkennt man ohne eigene Farbe, auch im dunklen Theme.

**Alternatives considered**: Graue Hintergrundfarbe. Wurde verworfen, weil das mit der Auswahlfarbe kollidiert und im dunklen Theme schlecht aussieht.

## R5 – Früheren Bereich in der Grafik andeuten

**Befund**: Die Grafik zeichnet keine durchgehende Blockskala. Jeder Abschnitt (`DiskSegment`) bekommt mindestens `MIN_BLOCK_WIDTH`, und zwischen den Abschnitten liegen Lücken. Innerhalb eines Abschnitts verläuft die Darstellung linear (`_overlay_x` in `partition_bar.py`, genutzt für die Überlagerungen „nicht gespeichert“ usw.). `DiskSegment.start_blocks` zählt lokal je Datenträger.

**Decision**:
1. Eine reine Funktion `deleted_ranges(layouts, entry) -> dict[int, tuple[int, int]]` in `disk_set.py` liefert je Datenträger den lokalen Bereich `(local_start, local_end)` des Rests. Sie nutzt dieselbe Aufteilung wie `split_partitions`: Dafür baut sie aus dem Rest einen vorübergehenden `PartitionEntry` und ruft `split_partitions(layouts, [entry])` auf. Danach gibt sie `local_start`/`local_size` der Teile zurück. Nachtrag aus der Umsetzung (T021): Wie bei Partitionen nimmt der letzte Datenträger alles auf, was hinter seinem Bereich liegt (Spec 013). Ein Bereich hinter allen Datenträgern fällt also nicht weg. Die Umrandung zeigt nur den Teil, den die Grafik dort zeichnet. Liegt keiner der gezeichneten Abschnitte im Bereich, erscheint keine Umrandung.
2. `PartitionBarWidget.set_deleted_range(range | None)` merkt sich den lokalen Bereich. `paintEvent` zeichnet nach allen Abschnitten **ein** Rechteck vom linken Rand (x des Startblocks im ersten überdeckten Abschnitt) bis zum rechten Rand (x des Endblocks im letzten überdeckten Abschnitt), über die Lücken hinweg. Gezeichnet wird es gestrichelt (`Qt.PenStyle.DashLine`), 2 px, in einer neuen Farbe `DELETED_OUTLINE_COLOR = "#1f4fbf"` (dunkelblau), oben und unten um 1 px eingerückt. Verkürzt dargestellte Abschnitte (`display_blocks`, Spec 013) werden wie bei den Überlagerungen anteilig über `_overlay_x` abgebildet.
3. `DiskView.show_deleted_ranges(ranges: dict[int, tuple[int, int]] | None)` verteilt die Bereiche auf die Balken und scrollt zur ersten Zeile mit Bereich. `select_key(...)` mit einem echten Schlüssel und `clear_selection()` entfernen die Bereiche. `_rebuild` setzt sie zurück.
4. `MainWindow` merkt sich `layouts` und `deleted` des geöffneten Satzes. `_on_table_deleted_selected(n)` hebt die Auswahl in der Grafik auf und zeigt den Bereich von Rest `n`. `None` blendet ihn aus. Ein Klick in die Grafik wählt wie bisher nur Abschnitte aus und entfernt damit den Bereich (FR-004).

**Rationale**: Die Aufteilung auf Datenträger kommt aus derselben Funktion wie bei Partitionen. Damit liegt die Umrandung genau dort, wo eine Partition mit diesen Werten läge. Die Farbe unterscheidet sich vom roten Warnrahmen (`#d00000`, gestrichelt) und von der Auswahl (Highlight, durchgezogen, 3 px).

**Alternatives considered**: Reste als eigene Abschnitte in die Grafik einfügen. Das wurde verworfen, weil es die Aufteilung der echten Partitionen verändern würde und Reste dann ohne Auswahl sichtbar wären (Klärung Q2). Ein Legenden-Eintrag für die Umrandung wurde zurückgestellt: Die Umrandung erscheint nur nach einer Auswahl in der Tabelle, die Zeile erklärt sie per Tooltip. Die zweizeilige Legende (Spec 016) bleibt unverändert.

## R6 – Einträge im Analyse-Log

**Decision**: In `_step_partition_table` bekommt der Fall `ENTRY_DELETED` einen eigenen Eintrag (Stufe Info) statt `empty += 1`:

- Bei erfolgreicher Tabelle: `Eintrag {n} „{name}“: Rest einer gelöschten Partition (Typ-Byte $00), früher Start bei Block {start}, {_blocks(size)} – wird in der Partitionstabelle als gelöscht gezeigt.` Werte: Dateiversatz und `Byte $00`. Sprungziel: `LogTarget(TARGET_DELETED, n)`.
- Bei fehlerhafter Tabelle: derselbe Satz mit `– erkannt, wird wegen des Fehlers nicht angezeigt.` und ohne Sprungziel (wie bei Partitionen).
- Ein leerer Name erscheint als `Eintrag {n} ohne Namen: …`.
- Die Zählung `… leere Einträge in Sektor n übersprungen.` zählt nur noch echte leere Einträge.
- Das Ergebnis des Schritts wird ergänzt: `5 Partitionen gefunden, dazu 2 Reste gelöschter Partitionen.` (ohne Reste wie bisher).

`MainWindow._on_log_target` bekommt einen Zweig für `TARGET_DELETED`. Er wechselt zum Reiter der Partitionstabelle und wählt die Zeile aus. Damit zeigt die Grafik auch den Bereich an.

Glossar: neuer Begriff `"gelöschte Partition"` mit dem Text „Eine gelöschte Partition hinterlässt einen Rest in der Partitionstabelle: HD-Tools setzt beim Löschen nur das Typ-Byte auf $00, Name, Start und Größe bleiben stehen. Ein leerer Eintrag ist dagegen ganz mit Nullen gefüllt.“ Muster: `r"\bgelöschte(?:n|r)? Partition(?:en)?\b"`.

**Rationale**: Die Stufe Info passt, weil ein Rest kein Fehler ist, sondern der normale Zustand nach dem Löschen. Die Sollwerte des Generators (`expected_hints`) enthalten nur Hinweise, deshalb bleiben `expected.json` und die Szenariodateien unverändert (FR-012).

## R7 – Nachbildungen der Auswertung ohne Qt

**Befund**: `tools/vice_testdata/evaluate.py` und `analyse()` in `tests/test_analysis_log.py` rufen dieselben Funktionen in derselben Reihenfolge auf wie `MainWindow._show_disk_set` und übergeben `build_open_log` das ganze `PartitionTableResult`.

**Decision**: Die Reihenfolge der Auswertung bleibt gleich. `evaluate.py` bleibt unverändert, weil Reste aus `result.deleted` und `entry_decision` ins Log kommen. `analyse()` bleibt in der Pipeline gleich. Seine Quellen (`sources["table"]`) enthalten `deleted` bereits über das Ergebnis. Der Docstring von `evaluate.py` bekommt einen Satz zu Spec 029, damit die Prüfung nach CLAUDE.md sichtbar ist.

## R8 – Abdeckungsregel und betroffene Tests

**Decision**: `tests/log_coverage.py` bekommt bei erfolgreicher Tabelle zwei Prüfungen:
1. **Reste:** Für jeden Eintrag in `table.deleted` gibt es genau einen Log-Eintrag mit `target == LogTarget(TARGET_DELETED, n)` und Stufe Info. Umgekehrt verweist jeder Eintrag mit `TARGET_DELETED` auf eine Nummer in `table.deleted`.
2. **0 Blöcke:** Jede Partition mit `size_scsi_blocks == 0` hat genau einen Log-Eintrag mit Stufe Hinweis, ihrem Sprungziel und dem Text `0 Blöcke groß`. Partitionen mit Größe > 0 haben keinen solchen Eintrag.

Weitere betroffene Tests:
- `tests/test_real_images.py::test_log_counts_deleted_entries_as_empty_entries` hält das bisherige Verhalten fest (Reste zählen als leer) und wird umgestellt: Leere Einträge plus Reste plus erkannte Einträge ergeben je Sektor 8. Die Reste entsprechen `scenario_values.deleted`.
- Mutation `alle_typen-typ-null`: Typ `00` an Partition 4 erzeugt jetzt einen Rest. Die erwarteten Werte (`partitions: 7`, `hints: 0`, Text „7 Partitionen“) bleiben gültig, der Kommentar „wie ein gelöschter Eintrag“ wird zu „ergibt einen Rest“ präzisiert. Es kommt eine Prüfung hinzu, dass genau ein Rest Nummer 4 entsteht.
- Mutation `alle_typen-groesse-null`: `open_item` entfällt. Erwartet wird Stufe `HINT` mit Text „0 Blöcke groß“ (`hints: 1`).
- Systematischer Durchlauf (3.072 Varianten): Einzelne Bytes in leeren Einträgen werden zu Resten. Die Abdeckungsregel prüft das automatisch, neue Erwartungswerte sind nicht nötig.

## R9 – Hinweis bei Partitionen mit 0 Blöcken

**Decision**: In `_step_partition_table` bekommt eine übernommene Partition mit `size_scsi_blocks == 0` die Stufe Hinweis mit dem Satz `– übernommen. Sie ist laut Partitionstabelle 0 Blöcke groß.` und Sprungziel zur Partition. Gründe aus `placements` gibt es für sie nicht: `partition_placements` erzeugt für 0 Blöcke keine Gründe (Spec 028, Edge Case). Beide Sätze stehen deshalb nie zusammen. Grafik und Tabelle bleiben unverändert.

**Rationale**: Das ist die kleinste Änderung, die den Befund aus Spec 025 (N1 B7) sichtbar macht. Ob HD-Tools solche Einträge selbst erzeugen kann, bleibt offen. Der Hinweis schadet in keinem Fall.

## R10 – Laufzeit

Die zusätzliche Arbeit ist ein Vergleich von 3 Feldern je Eintrag (höchstens 256 Einträge), dazu ein Datentyp je Rest. Die Laufzeit der Testsuite steigt nur durch die neuen Tests (geschätzt unter 2 s, SC-005: höchstens 5 s).

## Ausgangslage (T001, 2026-12-17)

`.venv/bin/python -m pytest -q` vor jeder Änderung: 864 Tests bestanden in 27,9 s (Wandzeit 28,1 s).

## Nachmessung (T034, 2026-12-17)

`.venv/bin/python -m pytest -q` nach der Umsetzung: 920 Tests bestanden in 31,4 s (Ausgangslage 864 Tests in 27,9 s). Das sind 3,5 s mehr, SC-005 (höchstens 5 s) ist erfüllt. Mutationstests (Katalog und systematischer Durchlauf) laufen ohne Absturz und ohne Hänger. Die Abdeckungsregel prüft im systematischen Durchlauf jetzt auch Reste und Partitionen mit 0 Blöcken. Die Tests mit den Sollwerten des Generators (`expected_hints`, `expected.json`) sind unverändert grün (FR-012).

## Handprüfung (T035, 2026-12-17)

Bildschirmfotos der Anwendung (offscreen) mit `geloescht`:
- Szenario 1: Die Reste 3 DRITTE (870, 1600) und 5 LETZTE (3153, 342) stehen kursiv und gedämpft hinter den 5 Partitionen, Typ „gelöscht“, übrige Spalten „–“.
- Szenario 2: Nach Auswahl von Rest 3 liegt eine blaue gestrichelte Umrandung über dem früheren Bereich. Weil die Blöcke bei 32 MB Plattengröße schmal sind, ist sie nur wenige Pixel breit, aber deutlich vom roten Warnrahmen und der Auswahl zu unterscheiden.
- Szenario 3: Ergebnis von Schritt 7 „5 Partitionen gefunden, dazu 2 Reste gelöschter Partitionen.“

Die Szenarien 4–7 sind durch automatische Tests abgedeckt (`test_log_lists_remnants_of_following_sectors`, `test_remnant_across_a_drive_boundary_outlines_two_rows`, `test_remnants_of_every_real_image`, `test_partition_of_size_zero_gets_a_hint`, Mutation `alle_typen-groesse-null`).
