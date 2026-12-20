# Research: Lage der Partitionen je Datenträger prüfen

## R1 – Heutiger Stand

- `read_partition_table` setzt `PartitionEntry.extends_beyond_file_end`, wenn das Ende der Partition hinter `available_end_bytes` liegt. Den Wert liefert `available_end_blocks(layouts)` in `disk_set.py`: das Ende der am weitesten hinten liegenden vorhandenen Datei. Aufgerufen wird das in `MainWindow._show_disk_set`, `tools/vice_testdata/evaluate.py` und `analyse()` in `tests/test_analysis_log.py`.
- Das Analyse-Log (`_step_partition_table`) schreibt für solche Partitionen „… – übernommen. Sie reicht über das Ende der vorhandenen Dateien hinaus.“ (Hinweis, Sprung zur Partition).
- Die Grafik (`build_disk_segments`) entscheidet je Datenträger mit dem eigenen Bereich: Teilstücke bekommen `unstored_from_blocks` (grau, hinter dem Dateiende im Bereich), `missing_from_blocks` (rot, fehlende Datei oder hinter Bereich und Datei des letzten Datenträgers) und `unused_from_blocks` (Kreuzschraffur, hinter dem Bereich in der Datei des letzten Datenträgers). `truncated` (gestrichelte rote Umrandung) ist gesetzt, wenn eines davon zutrifft oder `extends_beyond_file_end` gilt.
- Der Tooltip (`segment_tooltip`) zeigt dazu die allgemeinen Zeilen „⚠ Reicht über das Dateiende hinaus“ und „⚠ Liegt hinter dem Ende laut Laufwerkstabelle“.
- Teilstücke auf einem Datenträger, der nicht in der Laufwerkstabelle steht, liegen in dessen Datei. Die Grafik zeigt sie deshalb ohne Kennzeichnung (`luns_entfernt`: `ZWEITE` ab 12288, `D41` ganz).

## R2 – Einzige Quelle für „ohne passende Daten“

**Decision**: Eine neue Funktion `partition_placements(layouts, parts_by_disk)` in `disk_set.py` liefert für jede betroffene Partition die Gründe (`PlacementReason`). Sie leitet die Gründe (a), (b), (c) hinter dem Tabellenende und (d) aus denselben Abschnitten ab wie die Grafik (`build_disk_segments`). Grund (c) für Datenträger außerhalb der Laufwerkstabelle leitet sie aus `DiskLayout.in_drive_map` ab. Log, Tooltip und Abdeckungsregel nutzen nur diese Funktion.

**Rationale**: Grafik und Log können nicht auseinanderlaufen (FR-002, SC-001). Spec 025 hat das bei „nicht gespeichert“ genauso gelöst (`_unstored_reason`).

**Alternatives considered**: eine eigene Intervallrechnung neben der Grafik (doppelte Logik, Risiko von Abweichungen); `available_end_bytes` je Datenträger an `read_partition_table` übergeben (die Tabelle kennt die Aufteilung auf Datenträger nicht, und die Reihenfolge der Auswertung müsste sich ändern).

## R3 – Zuordnung der Abschnitte zu Gründen

Je Teilstück einer Partition auf Datenträger *i* (Startblock `s_i`, lokale Werte aus dem Segment):

| Lage laut Segment / Datenträger | Grund | Block (global) |
|---|---|---|
| Datenträger fehlt (`layout.missing`) | (b) fehlender Datenträger | Start des Teilstücks |
| Datenträger nicht in der Laufwerkstabelle (nicht 0/0) | (c) nicht in der Laufwerkstabelle | Start des Teilstücks |
| `unstored_from_blocks` | (a) hinter dem Ende der Datei | `s_i + unstored_from` |
| `unused_from_blocks` | (c) hinter dem Ende der Laufwerkstabelle | `s_i + unused_from` |
| `missing_from_blocks`, Datenträger vorhanden, eigenes Ende bekannt (`owned_end_block` nicht `None`) | (c) hinter dem Ende der Laufwerkstabelle | `s_i + missing_from` |
| `missing_from_blocks`, Datenträger vorhanden, Ende unbekannt (keine Endmarke) | (d) hinter dem Ende der vorhandenen Dateien | `s_i + missing_from` |

- Ein vorhandener Datenträger, der nicht der letzte ist, hat nie `missing_from_blocks`, weil seine Teilstücke am Bereichsende abgeschnitten werden. „Fehlt“ und „nicht gespeichert“ schließen sich je Teilstück aus.
- Die Gründe werden nach Block sortiert. Aufeinanderfolgende Gründe derselben Art werden zusammengefasst: Der Block der ersten Stelle bleibt, die Dateinamen werden aufgezählt (Edge Case „viele fehlende Datenträger“).
- **Nachtrag aus der Umsetzung**: Die Abschnitte werden **je Teilstück für sich** gebildet (`build_disk_segments(layout, i, (part,))`). Die Grafik kürzt überlappende Teilstücke auf das Ende ihres Vorgängers. Bei der Mutation `hinter_dateiende-riesige-partition` blieb so von Partition 3 nur ein Abschnitt der Breite 0, und ihr Grund ging verloren. Die Abdeckungsregel prüft deshalb: Jede umrandete Partition hat Gründe, und jede Partition mit Gründen hat genau einen Hinweis. Eine Partition mit Gründen kann ohne sichtbare Umrandung bleiben, wenn die Grafik sie wegen einer Überlappung ganz verdeckt.
- Partitionen mit 0 Blöcken und das tolerierte Block-Loch erzeugen keine Gründe, weil sie keine Abschnitte mit Überlagerung haben.
- Ohne gültige Partitionstabelle gibt es keine Teilstücke und damit keine Gründe.

## R4 – Wortlaut der Hinweise

**Decision**: Ein Satz je Grund. Der Log-Eintrag bleibt „Partition N „Name“, Typ …, Start bei Block …, … – übernommen.“, und die Sätze werden angehängt:

- (a) „Sie reicht über das Ende der Datei {datei} hinaus (ab Block {g}).“
- (b) „Sie liegt ab Block {g} auf dem fehlenden Datenträger {datei}.“ (zusammengefasst: „… auf den fehlenden Datenträgern {datei1}, {datei2}.“)
- (c) Datenträger außerhalb der Tabelle: „Sie liegt ab Block {g} auf {datei}, der nicht in der Laufwerkstabelle steht; HD-DOS erreicht diesen Teil nicht.“
- (c) hinter dem Tabellenende: „Sie reicht über das Ende der Laufwerkstabelle hinaus (ab Block {g}); HD-DOS erreicht diesen Teil nicht.“
- (d) „Sie reicht über das Ende der vorhandenen Dateien hinaus (ab Block {g}).“

**Rationale**: (a) behält den Teiltext „reicht über das Ende der“. Damit bleiben die erwarteten Hinweise von `hinter_dateiende` (Szenariodatei, `expected.json`) unverändert. (d) ist der bisherige Text und gilt nur noch, wenn das Ende der Laufwerkstabelle unbekannt ist. Jeder Satz nennt Datei und Block (SC-004).

**Alternatives considered**: ein Satz je Teilstück (abgelehnt in den Clarifications); allgemeiner Text ohne Datei (abgelehnt, SC-004).

## R5 – Grafik und Tooltip

**Decision**:
- `build_disk_segments(layout, disk_index, parts, placements=None)` bekommt das Ergebnis von `partition_placements` als optionalen Parameter. Das Segment trägt die Sätze der Partition (`placement_notes`). Der Tooltip zeigt sie anstelle der allgemeinen Zeilen „⚠ Reicht über das Dateiende hinaus“ und „⚠ Liegt hinter dem Ende laut Laufwerkstabelle“, jeweils mit „⚠ “ davor. Ohne `placements` (alte Aufrufe, Tests) bleibt der Tooltip wie bisher.
- `truncated` wird zusätzlich gesetzt, wenn das Teilstück auf einem Datenträger außerhalb der Laufwerkstabelle liegt (nicht 0/0). Damit bekommt Grund (c) die gestrichelte Umrandung (FR-002).
- `partition_placements` ruft `build_disk_segments` ohne `placements` auf. Das Ergebnis ist unabhängig von `placement_notes`, deshalb gibt es keinen Kreis.

**Rationale**: Der Tooltip gehört zum Teilstück, nennt aber alle Gründe der Partition. Damit sind Tooltip und Log gleich (FR-005).

## R6 – `extends_beyond_file_end` und `available_end_blocks`

**Decision**: Beide bleiben unverändert erhalten. Das Log nutzt das Kennzeichen nicht mehr.

**Rationale**: Ist `extends_beyond_file_end` gesetzt, liegt das Ende der Partition hinter jeder vorhandenen Datei. Der Datenträger, dem dieser Block gehört, fehlt dann oder ist dort hinter seinem Dateiende, und das Teilstück hat deshalb immer einen der Gründe (a)–(d). Das Kennzeichen ist also eine Teilmenge und für die Hinweise überflüssig. Es wird aber weiter genutzt: vom Testdaten-Generator (`expect_beyond_end`, `build.py`), von `Evaluation.partitions`, den Mutationstests und mehreren Tests. Ein Entfernen wäre ein eigenes Refactoring ohne Nutzen für dieses Feature.

## R7 – Reihenfolge der Auswertung und Nachbildungen

**Decision**: Die Reihenfolge in `MainWindow._show_disk_set` bleibt gleich. `build_open_log` berechnet `partition_placements(layouts, parts_by_disk)` selbst, aus Werten, die es schon bekommt. `MainWindow` ruft die Funktion zusätzlich für die Segmente auf.

**Folge für die Nachbildungen**: `tools/vice_testdata/evaluate.py` und `analyse()` rufen `build_open_log` mit denselben Argumenten auf und bekommen die neuen Hinweise automatisch. Ihre Pipeline braucht keine Änderung. `analyse()` gibt zusätzlich `placements` in `sources` zurück, für die Abdeckungsregel (CLAUDE.md: ausdrücklich geprüft).

## R8 – Analyse-Log

- Schritt „Partitionstabelle lesen“: Der Eintrag einer Partition mit Gründen hat Stufe Hinweis und die angehängten Sätze aus R4. Er ersetzt den bisherigen „reicht über“-Eintrag. `_step_partition_table` bekommt die Gründe als zusätzlichen Parameter (`placements`, Standard leer).
- Glossar: neuer Begriff „nicht erreichbar“ („Nicht erreichbar ist ein Teil einer Partition, den HD-DOS über die Laufwerkstabelle nicht findet: auf einem Datenträger, der dort nicht steht, oder hinter ihrem Ende.“), Muster `\bnicht erreichbar\b|\berreicht diesen Teil nicht\b`. „Datenträger“, „Laufwerkstabelle“ und „nicht gespeichert“ sind schon vorhanden.
- Abdeckungsregel (`tests/log_coverage.py`): Die Prüfung über `extends_beyond_file_end` wird ersetzt. Jede Partition, die in einem Segment `truncated` ist, hat genau einen Hinweis mit Sprung zu ihr und mindestens einem Satz aus R4. Jede Partition ohne `truncated` hat keinen solchen Satz.

## R9 – Testdaten und erwartete Hinweise

- `hinter_dateiende`: Der Teiltext „reicht über das Ende der“ passt weiter (R4 (a)), daher keine Änderung.
- `luns_entfernt` (mit `.s10`): Neu sind zwei Hinweise (`ZWEITE` ab Block 12288 und `D41` ab Block 14416, beide auf `luns_entfernt.s10`, nicht in der Laufwerkstabelle). `expected_hints` in `tools/vice_testdata/scenarios/luns_entfernt.toml` und `test_data/real/luns_entfernt.expected.json` bekommen die Teiltexte „„ZWEITE““ und „„D41““ zusammen mit „nicht in der Laufwerkstabelle steht“, und zwar so, wie `build_expected` sie schreibt. Ob die Dateien zueinander passen, prüft optional `build luns_entfernt` (VICE, ca. 1–2 min, Ergebnis `UNVERÄNDERT`).
- Übrige Szenarien: Keine Partition liegt ohne passende Daten.

**Vorversuch (16.12.2026, Prototyp mit `build_disk_segments` über alle 18 eingecheckten Szenarien)**: Betroffene Teilstücke gibt es nur in diesen Fällen:

| Satz | Partition | Datenträger | Lage (global) | Grund nach R3 |
|---|---|---|---|---|
| `hinter_dateiende` | `D81` | `hinter_dateiende.dhd` | ab Block 2048 nicht gespeichert | (a) |
| `luns_entfernt` | `ZWEITE` | `luns_entfernt.s10` (nicht in Tabelle) | ab Block 12288 | (c) |
| `luns_entfernt` | `D41` | `luns_entfernt.s10` (nicht in Tabelle) | ab Block 14416 (ganz) | (c) |
| `luns_entfernt` ohne `.s10` | `ZWEITE`, `D41` | `luns_entfernt.s01` | ab Block 12288 bzw. 14416 fehlend, Ende bekannt | (c) hinter dem Tabellenende |
| `luns_grenze` ohne `.s10` | `GRENZE`, `D81`, `ZWEITE` | `luns_grenze.s10` (fehlt) | ab 8192, 8720, 10320 | (b) |
| `luns_grenze` ohne `.s01` | `ZWEITE`, `D41` | `luns_grenze.s01` (fehlt) | ab 14336, 14416 | (b) |

Bei `luns_grenze` ohne `.s01` ist das Teilstück von `ZWEITE` auf `.s10` heute schon `truncated`, weil `extends_beyond_file_end` für die ganze Partition gilt. Es hat selbst keinen Grund, die Partition hat aber über ihr Teilstück auf `.s01` einen. Die Abdeckungsregel prüft deshalb je Partition, nicht je Teilstück.
- Mutationskatalog (`tests/mutations.py`): Das Merkmal `beyond` stützt sich künftig auf die Gründe (Partitionen mit mindestens einem Grund) statt auf `extends_beyond_file_end`. Erwartungen: `luns_grenze-dhd-halbiert` bekommt Partition 1 (und weitere, falls sie hinter Block 4096 im Bereich der DHD-Datei liegen), `luns_grenze-s10-fehlt` die Partitionen auf `.s10`. `open_item` entfällt bei beiden, Stichwort wird der neue Satz. Die übrigen Einträge mit `beyond` werden geprüft und, wo nötig, angepasst. Jede Abweichung muss sich aus R3 erklären lassen.

## Ausgangslage (T001, 16.12.2026)

Volle Suite vor der Umsetzung: 844 Tests grün, 27,3 s (`QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q`).

## Ergebnis der Umsetzung (T028–T032, 16.12.2026)

- Volle Suite: 862 Tests grün in 27,9 s (vorher 844 in 27,3 s), also 0,6 s langsamer (SC-005: höchstens 5 s).
- Mutationstests (Katalog mit 55 Einträgen, systematischer Durchlauf, Stichprobe im Hauptfenster): grün, keine Abstürze, keine Hänger. Drei Katalogeinträge haben neue Erwartungen: `luns_grenze-dhd-halbiert` (Partition 1, Grund (a)), `luns_grenze-s10-fehlt` (Partitionen 1–3, Grund (b)), `luns_grenze-slot-start-rueckwaerts` (zusätzlich Partition 1, Grund (a), weil `.s01` dort bei Block 0 beginnt). `open_item` entfällt bei den ersten beiden.
- SC-002: Hinweise je echtem Abbild vorher/nachher gleich, außer `luns_entfernt` (1 → 3). „Vorher“ ist zurückgerechnet aus dem alten Kennzeichen `extends_beyond_file_end`.
- `build luns_entfernt` mit VICE: `UNVERÄNDERT` (41 s). Szenariodatei und `expected.json` passen zueinander.
- `tools/vice_testdata/evaluate.py`: Die Pipeline ist unverändert, nur der Docstring ist ergänzt (research R7).

## Nachtrag R10 – Blockzählung im Tooltip (Ansicht von Hand, 16.12.2026)

- **Befund**: Im Tooltip von `ZWEITE` (`luns_entfernt` ohne `.s10`) stand „Nicht vorhanden ab Block 4096“. Diese Bereichszeilen zählen seit Spec 013 ab dem Anfang des Datenträgers. Der neue Satz und das Log nennen dagegen „ab Block 12288“ im gemeinsamen Blockbereich. Gemeint ist dieselbe Stelle.
- **Decision** (per Dialog): Beide Zählungen. Die Bereichszeilen „Nicht genutzt / Nicht gespeichert / Nicht vorhanden ab …“ im Tooltip einer Partition lauten jetzt „ab Block 12288 (Block 4096 auf luns_entfernt.s01)“. `DiskSegment` hat dafür `disk_start_block` und `disk_file_name`, beide gesetzt von `build_disk_segments`. Ohne Dateinamen (einzelne Datei über `build_segments`) bleibt die alte Form.
- Die Tooltips der freien, nicht gespeicherten und fehlenden Bereiche selbst („Start: … Blöcke“) zählen weiter je Datenträger. Das ist unverändert und nicht Teil dieser Entscheidung.
- Analyse-Log nicht betroffen (nur Tooltip). Tests: `tests/test_partition_layout.py`, `tests/test_disk_set.py` (echter Satz ohne `.s10`). Suite: 864 Tests grün, 28,3 s.
