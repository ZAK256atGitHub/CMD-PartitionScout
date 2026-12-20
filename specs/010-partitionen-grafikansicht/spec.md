# Feature Specification: Partitionen in der grafischen Datenträgerdarstellung

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-11

**Status**: Implemented

**Input**: User description: "Die bereits eingelesenen CMD-HD-Partitionen sollen auch in der grafischen Datenträgerdarstellung eingezeichnet werden – proportional an ihrer echten Position, beschriftet, farbig je Typ, mit Mindestbreite, „Nicht zugeordnet“-Bereichen, Warnkennzeichnung bei Überschreitung des Dateiendes, Tooltip und einer mit der Partitionstabelle beidseitig verknüpften Einfachauswahl. Der rote CMD-HD-Marker bleibt erhalten."

## Abgelöst oder geändert durch

Spätere Specs haben einzelne Anforderungen dieser Spec abgelöst oder geändert. Der ursprüngliche Text unten bleibt unverändert stehen; es gilt die hier genannte neue Anforderung. Abgleich mit Code und Tests: `docs/SPEC_ABDECKUNG.md` (Stand 17.12.2026).

| Anforderung | Ursprünglich (kurz) | Abgelöst oder geändert durch | Was jetzt gilt |
|---|---|---|---|
| FR-021 | Farblegende mit allen Typen und „Nicht zugeordnet“ | [Spec 012](../012-cmd-hd-scsi-luns/spec.md) FR-019; [Spec 013](../013-tabellenende-nicht-gespeichert/spec.md) FR-011; [Spec 015](../015-gekuerzte-laufwerke/spec.md) FR-008; [Spec 016](../016-legende-zweizeilig/spec.md) FR-001 | Die Legende hat 13 Einträge in zwei Zeilen: 9 Partitionstypen und die Bereiche „Nicht zugeordnet“, „Nicht vorhanden“, „Nicht gespeichert“ und „Nicht genutzt“. |
| SC-004 | Partition 3 von `empty_x64sc_` mit Warnung | [Spec 021](../021-vice-testdaten-generator/spec.md) FR-008, FR-031 | Geprüft an `hinter_dateiende` und einem nachgebauten Abbild. |
| SC-009 | Legende mit genau 10 Einträgen | [Spec 012](../012-cmd-hd-scsi-luns/spec.md) FR-019; [Spec 013](../013-tabellenende-nicht-gespeichert/spec.md) FR-011; [Spec 015](../015-gekuerzte-laufwerke/spec.md) FR-008 | 13 Einträge (siehe FR-021); die Farben stimmen weiter mit den Blockfarben überein. |

## Clarifications

### Session 2026-12-11

- Q: Soll unter dem Datenträgerbalken eine Farblegende der Partitionstypen stehen? → A: Ja, immer alle Typen (inkl. „Nicht zugeordnet“), sobald eine Datei mit gültiger Partitionstabelle geöffnet ist.
- Q: Durch die Mindestbreite kann der Marker optisch im falschen Block landen (z. B. empty_x64sc_.dhd: im „Nicht zugeordnet“-Block statt in der Systempartition). Wie soll der Marker positioniert werden? → A: Relativ zu dem Block, in dem seine Byteposition liegt, damit er immer im richtigen Block erscheint (ersetzt „Marker unverändert“).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Partitionen maßstabsgetreu im Datenträgerbalken sehen (Priority: P1)

Als Benutzer möchte ich die Partitionen einer geöffneten DHD-Datei als Blöcke im grafischen Datenträgerbalken sehen, damit ich auf einen Blick erkenne, wo welche Partition liegt und wie groß sie im Verhältnis zur Platte ist.

**Why this priority**: Die grafische Lage der Partitionen ist der Kern des Features und ohne weitere Funktionen nutzbar.

**Independent Test**: `drive56.dhd` öffnen und prüfen, dass im Datenträgerbalken ein Block für Partition 0 (SYSTEM) und ein Block für Partition 1 (NATIVE#01) erscheinen, deren Lage und Breite ihren Start- und Größenwerten im Verhältnis zur Dateigröße entsprechen.

**Acceptance Scenarios**:

1. **Given** eine DHD-Datei mit gültiger Partitionstabelle ist geöffnet, **When** der Datenträgerbalken angezeigt wird, **Then** enthält er für jede gültige Partition genau einen Block.
2. **Given** ein Partitionsblock ist sichtbar, **When** seine Lage betrachtet wird, **Then** beginnt er an der Position, die seiner Startposition relativ zur Dateigröße entspricht, und seine Breite entspricht seiner Größe relativ zur Dateigröße (vorbehaltlich der Mindestbreite).
3. **Given** ein Partitionsblock ist sichtbar, **When** seine Beschriftung betrachtet wird, **Then** zeigt er Partitionsnummer, Name, Typ und Größe in einer benutzerfreundlichen Einheit; nicht passender Text wird abgeschnitten.
4. **Given** Partitionen unterschiedlichen Typs sind sichtbar, **When** ihre Farben verglichen werden, **Then** hat jeder Partitionstyp eine eigene, feste Farbe.
5. **Given** das Hauptfenster wird in der Größe verändert, **When** die Darstellung neu berechnet wird, **Then** bleiben Lage und Breite der Blöcke proportional zur neuen Balkenbreite.
6. **Given** eine Partition wäre proportional schmaler als die Mindestbreite, **When** sie gezeichnet wird, **Then** erhält sie die Mindestbreite und überlappt keinen anderen Block.
7. **Given** eine Datei mit gültiger Partitionstabelle ist geöffnet, **When** der Benutzer unter den Datenträgern schaut, **Then** zeigt eine Legende für alle Partitionstypen und „Nicht zugeordnet“ je ein Farbkästchen mit Bezeichnung; ohne gültige Partitionstabelle oder ohne geöffnete Datei ist keine Legende sichtbar.
8. **Given** der rote CMD-HD-Marker ist sichtbar, **When** Partitionen eingezeichnet sind, **Then** bleibt der Marker sichtbar, liegt über den Partitionsblöcken und erscheint immer innerhalb des Blocks, der seine Byteposition enthält.

---

### User Story 2 - Nicht zugeordnete Bereiche und Problemfälle erkennen (Priority: P1)

Als Benutzer möchte ich freie Bereiche und Partitionen, die über das Dateiende hinausreichen, in der Grafik erkennen, damit ich den Zustand des Images richtig beurteile.

**Why this priority**: Ohne sichtbare Lücken und Warnungen würde die Grafik ein falsches Bild der Platte vermitteln.

**Independent Test**: `empty_x64sc_.dhd` öffnen und prüfen, dass der Bereich vor der Systempartition als „Nicht zugeordnet“ erscheint und Partition 3 (1581) am Balkenende abgeschnitten und mit einer Warnung gekennzeichnet ist.

**Acceptance Scenarios**:

1. **Given** vor der ersten Partition, zwischen zwei Partitionen oder nach der letzten Partition bis zum Dateiende liegt ein nicht belegter Bereich, **When** der Balken angezeigt wird, **Then** erscheint dort ein eigener Block mit der Bezeichnung „Nicht zugeordnet“ und seiner Größe.
2. **Given** eine Partition reicht über das Dateiende hinaus, **When** sie gezeichnet wird, **Then** endet ihr Block am rechten Rand des Balkens und ist mit einer deutlich sichtbaren Warnkennzeichnung (Warnsymbol „⚠“ in der Beschriftung und auffällige Umrandung) versehen.
3. **Given** eine Partition reicht über das Dateiende hinaus, **When** der Tooltip angezeigt wird, **Then** nennt er diesen Umstand ausdrücklich.
4. **Given** keine gültige Partitionstabelle wurde gelesen, **When** der Balken angezeigt wird, **Then** bleibt er wie bisher grau mit CMD-HD-Marker und enthält weder Partitions- noch „Nicht zugeordnet“-Blöcke.

---

### User Story 3 - Grafik und Tabelle gemeinsam auswählen (Priority: P2)

Als Benutzer möchte ich eine Partition in der Grafik oder in der Tabelle anklicken und sie an beiden Stellen markiert sehen, damit ich Tabellenzeile und Grafikblock einander zuordnen kann.

**Why this priority**: Die Verknüpfung erhöht den Nutzen deutlich, setzt aber die Darstellung aus Story 1 voraus.

**Independent Test**: `drive56.dhd` öffnen, den Block von Partition 1 anklicken und prüfen, dass Block und Tabellenzeile markiert sind; dann Tabellenzeile 0 anklicken und prüfen, dass nun nur Block und Zeile 0 markiert sind; Esc drücken und prüfen, dass nichts mehr markiert ist.

**Acceptance Scenarios**:

1. **Given** keine Auswahl besteht, **When** der Benutzer einen Partitionsblock anklickt, **Then** werden dieser Block und die zugehörige Tabellenzeile hervorgehoben.
2. **Given** keine Auswahl besteht, **When** der Benutzer eine Tabellenzeile anklickt, **Then** werden diese Zeile und der zugehörige Partitionsblock hervorgehoben.
3. **Given** ein Element ist ausgewählt, **When** der Benutzer ein anderes Element auswählt, **Then** ist ausschließlich das neue Element ausgewählt.
4. **Given** der Benutzer klickt einen „Nicht zugeordnet“-Block an, **When** die Auswahl aktualisiert wird, **Then** ist nur dieser Block hervorgehoben und in der Tabelle ist keine Zeile ausgewählt.
5. **Given** ein Element ist ausgewählt, **When** der Benutzer Esc drückt, **Then** ist weder in der Grafik noch in der Tabelle etwas ausgewählt.
6. **Given** ein Element ist ausgewählt, **When** die Datei geschlossen oder durch eine andere ersetzt wird, **Then** besteht danach keine Auswahl mehr.
7. **Given** die Tabelle ist auswählbar, **When** der Benutzer sie bedient, **Then** gibt es weiterhin keine Sortierung, Filterung, Kontextmenüs oder Bearbeitung.

---

### User Story 4 - Details per Tooltip (Priority: P3)

Als Benutzer möchte ich beim Überfahren eines Blocks mit der Maus alle Details sehen, damit ich auch bei schmalen, abgeschnittenen Blöcken die vollständigen Informationen erhalte.

**Why this priority**: Ergänzende Komfortfunktion; die Kerninformationen stehen bereits in Beschriftung und Tabelle.

**Independent Test**: Mit der Maus über den Block der Systempartition fahren und prüfen, dass Nummer, Name, Typ, Start und Größe (in Blöcken und benutzerfreundlicher Einheit) angezeigt werden.

**Acceptance Scenarios**:

1. **Given** ein Partitionsblock ist sichtbar, **When** der Mauszeiger darauf verweilt, **Then** zeigt ein Tooltip Nummer, Name, Typ, Startposition und Größe in Blöcken sowie die Größe in benutzerfreundlicher Einheit.
2. **Given** ein „Nicht zugeordnet“-Block ist sichtbar, **When** der Mauszeiger darauf verweilt, **Then** zeigt ein Tooltip die Bezeichnung „Nicht zugeordnet“, Startposition und Größe in Blöcken sowie die Größe in benutzerfreundlicher Einheit.

---

### Edge Cases

- Sehr kleine Partitionen (z. B. Systempartition mit 144 Blöcken in einer 33-MB-Datei) werden mit Mindestbreite gezeichnet; benachbarte Blöcke dürfen dadurch nicht überlappen und der Gesamtbalken darf nicht breiter als der Platzhalter werden.
- Wenn die Balkenbreite nicht für alle Blöcke in Mindestbreite ausreicht, muss die Anzeige bedienbar bleiben; Blöcke werden dann verkleinert, aber nie mit negativer Breite oder überlappend gezeichnet.
- Sehr kleine nicht belegte Bereiche erhalten ebenfalls die Mindestbreite und bleiben auswählbar.
- Eine Partition, deren Start bereits hinter dem Dateiende liegt, wird nicht gezeichnet (sie bleibt in der Tabelle sichtbar).
- Überlappende Partitionseinträge in fehlerhaften Tabellen dürfen keinen Absturz verursachen; die Grafik bleibt nutzbar.
- Partitionen mit unbekanntem Typ erhalten eine neutrale Farbe für „unbekannt“.
- Identische Namen ergeben getrennte Blöcke.
- Beschriftung, die nicht in den Block passt, wird abgeschnitten, ohne in Nachbarblöcke zu ragen.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Für jede gültige Partition der eingelesenen Partitionstabelle MUST im Datenträgerbalken genau ein Partitionsblock gezeichnet werden.
- **FR-002**: Startposition und Breite eines Blocks MUST proportional zu Startposition und Größe der Partition, bezogen auf die Dateigröße und die aktuelle Balkenbreite, berechnet werden; Startpositionen zählen ab Dateianfang.
- **FR-003**: Jeder Block MUST mindestens eine feste Mindestbreite von 6 Pixeln erhalten, sofern der Balken breit genug ist; Blöcke MUST sich nicht überlappen und MUST innerhalb des Balkens bleiben.
- **FR-004**: Jeder Partitionsblock MUST Partitionsnummer (Tabellen-Slot, 0 = System), Name, Typ und Größe in benutzerfreundlicher Einheit anzeigen; nicht passender Text MUST abgeschnitten werden.
- **FR-005**: Jeder Partitionstyp (System, Native, 1541, 1571, 1581, 1581CPM, Print Queue, Foreign, unbekannt) MUST eine feste, voneinander unterscheidbare Farbe erhalten.
- **FR-006**: Nicht belegte Bereiche vor der ersten Partition, zwischen Partitionen und nach der letzten Partition bis zum Dateiende MUST als eigene Blöcke mit der Bezeichnung „Nicht zugeordnet“ und ihrer Größe dargestellt werden.
- **FR-007**: Partitionen, die über das Dateiende hinausreichen, MUST am rechten Balkenrand abgeschnitten und mit Warnsymbol „⚠“ in der Beschriftung sowie auffälliger Umrandung gekennzeichnet werden.
- **FR-008**: Der rote CMD-HD-Marker MUST über den Blöcken liegen und MUST innerhalb des Blocks gezeichnet werden, der seine Byteposition enthält; innerhalb dieses Blocks wird er proportional zu seiner Lage im Abschnitt positioniert (auch wenn der Block per Mindestbreite vergrößert wurde). Ohne Partitionsblöcke oder außerhalb aller Abschnitte bleibt die bisherige dateiproportionale Position.
- **FR-009**: Ohne gültige Partitionstabelle MUST der Balken unverändert zum bisherigen Verhalten bleiben (grau, nur Marker).
- **FR-010**: Bei Fenstergrößenänderungen MUST die Blockgeometrie neu berechnet werden.
- **FR-011**: Beim Öffnen, Schließen oder Ersetzen einer Datei MUST die Grafik die Blöcke der aktuellen Datei zeigen bzw. leeren.
- **FR-012**: Jeder Block MUST beim Überfahren einen Tooltip mit Nummer (nur Partitionen), Name, Typ, Startposition und Größe in Blöcken sowie Größe in benutzerfreundlicher Einheit und ggf. dem Hinweis auf Überschreitung des Dateiendes zeigen.
- **FR-013**: Partitionsblöcke und „Nicht zugeordnet“-Blöcke MUST per Mausklick auswählbar sein; es MUST höchstens ein Element gleichzeitig ausgewählt sein.
- **FR-014**: Das ausgewählte Element MUST in der Grafik deutlich hervorgehoben werden.
- **FR-015**: Die Auswahl eines Partitionsblocks MUST die zugehörige Tabellenzeile auswählen; die Auswahl einer Tabellenzeile MUST den zugehörigen Partitionsblock auswählen. Die Zuordnung erfolgt über die interne Partitions-ID.
- **FR-016**: Die Auswahl eines „Nicht zugeordnet“-Blocks MUST jede Tabellenauswahl aufheben.
- **FR-017**: Esc MUST die Auswahl in Grafik und Tabelle aufheben; Schließen oder Ersetzen der Datei MUST die Auswahl ebenfalls aufheben.
- **FR-018**: Die Partitionstabelle MUST zeilenweise einfach auswählbar werden (Änderung gegenüber Spec 008 FR-013); Sortierung, Filterung, Suche, Kontextmenüs, Bearbeitung und Eigenschaftenfenster MUST weiterhin fehlen.
- **FR-019**: Darstellung und Auswahl MUST weder Partitionsdaten noch die DHD-Datei verändern.
- **FR-020**: Fehlerhafte Partitionsdaten (überlappend, Start hinter Dateiende) MUST ohne Absturz behandelt werden.
- **FR-021**: Unterhalb der Datenträgerdarstellung MUST eine Farblegende angezeigt werden, die für alle Partitionstypen (System, Native, 1541, 1571, 1581, 1581CPM, Print Queue, Foreign, unbekannt) sowie „Nicht zugeordnet“ Farbe und Bezeichnung zeigt – unabhängig davon, welche Typen in der Datei vorkommen. Die Legende MUST nur sichtbar sein, solange eine Datei mit gültiger Partitionstabelle geöffnet ist, und ist nicht interaktiv.

### Key Entities *(include if feature involves data)*

- **Belegungsabschnitt**: Ein zusammenhängender Bereich des Datenträgers in Dateireihenfolge; entweder eine Partition (mit Bezug auf deren Partitions-ID) oder „Nicht zugeordnet“. Besitzt Startposition und Größe in Blöcken sowie eine Warnkennzeichnung bei Überschreitung des Dateiendes.
- **Partitionsblock**: Grafische Darstellung eines Belegungsabschnitts mit berechneter Pixelposition, Pixelbreite, Farbe, Beschriftung und Tooltip.
- **Farblegende**: Feste Zuordnung Partitionstyp → Farbe (inkl. „Nicht zugeordnet“), dieselbe Zuordnung wie bei den Blöcken.
- **Partitionsauswahl**: Gemeinsamer Auswahlzustand von Grafik und Tabelle; leer, eine Partitions-ID oder ein nicht zugeordneter Abschnitt.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Für beide Testdateien wird in 100 % der Prüfungen für jede gültige Partition genau ein Block gezeichnet.
- **SC-002**: Muss kein Block auf die Mindestbreite vergrößert werden, weichen Lage und Breite jedes Blocks höchstens 1 Pixel von der proportionalen Berechnung ab; andernfalls weichen die übrigen Blöcke höchstens um die insgesamt zugeschlagene Mindestbreite ab, und ihre Reihenfolge bleibt erhalten.
- **SC-003**: In 100 % der Prüfungen überlappen sich keine Blöcke und kein Block ragt über den Balken hinaus, auch bei sehr schmalem Fenster.
- **SC-004**: Bei `empty_x64sc_.dhd` ist Partition 3 in 100 % der Prüfungen mit Warnkennzeichnung dargestellt.
- **SC-005**: Ein Klick auf einen Block oder eine Tabellenzeile führt in 100 % der Prüfungen zu genau einem konsistent markierten Element in Grafik und Tabelle.
- **SC-006**: Nach Esc, Schließen oder Ersetzen der Datei besteht in 100 % der Prüfungen keine Auswahl.
- **SC-007**: Der CMD-HD-Marker liegt in 100 % der Prüfungen (beide Testdateien, verschiedene Fensterbreiten) sichtbar innerhalb des Blocks der Systempartition, die seine Byteposition enthält.
- **SC-008**: Ein Benutzer kann zu jeder Partition innerhalb von 5 Sekunden die zugehörige Tabellenzeile finden (durch Anklicken des Blocks).
- **SC-009**: Die Legende enthält in 100 % der Prüfungen mit gültiger Partitionstabelle genau 10 Einträge, deren Farben mit den Blockfarben übereinstimmen.

## Assumptions

- Startposition und Größe der Partitionen liegen in 512-Byte-Blöcken vor und beziehen sich auf den Dateianfang (bestätigt mit `drive56.dhd`: System 384/144, NATIVE#01 528/7664 bei 8192 Blöcken Dateigröße).
- Die Gesamtbreite des Balkens ergibt sich weiterhin aus Spec 004 (proportional zur größten dargestellten Datei); die Partitionen werden innerhalb dieses Balkens relativ zur Dateigröße angeordnet.
- Die Balkenhöhe darf moderat erhöht werden, damit drei Beschriftungszeilen lesbar sind.
- Die Partitionsnummer ist die Slot-Nummer aus der Partitionstabelle, wie sie auch die Tabelle zeigt.
- Die konkrete Farbpalette wird im Plan festgelegt; Hauptsache: Typen sind unterscheidbar und Text bleibt lesbar.
- Hervorhebung der Auswahl erfolgt über eine deutliche Umrandung bzw. Schraffur, vergleichbar mit der Windows-Datenträgerverwaltung.
- Es wird weiterhin nur ein Datenträger gleichzeitig angezeigt; die Auswahl bezieht sich auf diesen Datenträger.

## Out of Scope

- Erstellen, Löschen, Verschieben, Umbenennen oder Formatieren von Partitionen
- Kontextmenüs, Doppelklick-Aktionen oder Eigenschaftenfenster
- Sortierung, Filterung oder Suche in der Tabelle
- Mehrfachauswahl
- Tastaturnavigation zwischen Blöcken (außer Esc zum Aufheben der Auswahl)
- Analyse der Dateisysteme innerhalb der Partitionen
- Gleichzeitige Darstellung mehrerer Datenträger
