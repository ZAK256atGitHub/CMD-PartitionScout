# Feature Specification: Analyse-Log

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-12

**Status**: Implemented

**Input**: User description: "Neuer Reiter 'Analyse' im oberen Bereich der Anwendung. Darin wird eine Art Log angezeigt, das alle Schritte detailliert, aber in einfacher Sprache, Schritt für Schritt festhält, wie die Dateien nach dem Öffnen verarbeitet werden. Es soll erkennbar sein, wie die Anwendung die Informationen Schritt für Schritt sammelt."

## Abgelöst oder geändert durch

Spätere Specs haben einzelne Anforderungen dieser Spec abgelöst oder geändert. Der ursprüngliche Text unten bleibt unverändert stehen; es gilt die hier genannte neue Anforderung. Abgleich mit Code und Tests: `docs/SPEC_ABDECKUNG.md` (Stand 17.12.2026).

| Anforderung | Ursprünglich (kurz) | Abgelöst oder geändert durch | Was jetzt gilt |
|---|---|---|---|
| FR-001a | Analyse 3/5 der Höhe, sonst höchstens 320 px | [Spec 019](../019-bereiche-trenner/spec.md) FR-005, FR-007 | Die Werte gelten nur noch als Startwerte; der Trenner zwischen den Bereichen ist frei verschiebbar. |
| SC-001 | `drive56.dhd`: 56 Slot-Einträge, Endmarke 3160064 | [Spec 024](../024-vice-mehrere-luns/spec.md) FR-011a | Geprüft an `viele_luns.dhd` allein. |
| SC-002 | `empty_x64sc_`: Endmarke in Slot 1 | [Spec 021](../021-vice-testdaten-generator/spec.md) FR-031 | Geprüft am Szenario `leer`. |

## Clarifications

### Session 2026-12-12

- Q: Wie fein soll das Log sein? → A: Hauptschritte als eigene Einträge; darunter aufklappbar jede Einzelentscheidung (z. B. jeder Slot der Laufwerkstabelle, jeder Partitionseintrag).
- Q: Technische Werte oder nur einfacher Text? → A: Jeder Schritt ist ein einfacher Satz; Offsets, Rohbytes und Blocknummern stehen zusätzlich in einer eigenen Spalte daneben.
- Q: Welche Öffnungsvorgänge? → A: Nur der letzte Öffnungsvorgang; das Log wird beim Öffnen neu gefüllt und beim Schließen geleert. Auch fehlgeschlagene Öffnungen (gesperrt, Datei fehlt, falsche Endung) werden protokolliert.
- Q: Zusatzfunktionen? → A: Stufen Info/Hinweis/Fehler farbig markiert; Log in die Zwischenablage kopieren; Log als Textdatei speichern; Klick auf einen Eintrag springt zur zugehörigen Stelle in den anderen Ansichten.
- Q: Reicht die Höhe des oberen Bereichs (max. 320 Pixel) für das Log? → A: Nein; solange der Reiter „Analyse“ aktiv ist, erhält der obere Bereich 3/5 der verfügbaren Höhe, bei den anderen Reitern gilt wieder die bisherige Höhe.
- Q: Welches Format hat die gespeicherte Datei? → A: Eine gut strukturierte Markdown-Datei statt Klartext; „Kopieren“ bleibt Klartext.
- Q: Wie erkennt man, welche Einträge springen können? → A: Eigene Spalte „Anzeigen in“ mit Link-Text, Hand-Mauszeiger, Hinweiszeile und Schaltfläche „Anzeigen“.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Nachvollziehen, wie eine Datei ausgewertet wurde (Priority: P1)

Als Benutzer möchte ich nach dem Öffnen einer DHD-Datei im Reiter „Analyse“ Schritt für Schritt lesen, was die Anwendung getan hat (Datei gesperrt, LUN-Dateien gesucht, Signatur gesucht, Konfigurationsblock gelesen, Laufwerkstabelle ausgewertet, Partitionstabelle gelesen, Datenträger angeordnet), damit ich verstehe, woher die angezeigten Informationen stammen.

**Why this priority**: Kern des Features; ohne diese Schrittfolge gibt es kein Log.

**Independent Test**: `test_data/drive56.dhd` öffnen und den Reiter „Analyse“ wählen. Das Log zeigt in der Reihenfolge der Verarbeitung die Hauptschritte, u. a. „Die Signatur ‚CMD HD‘ wurde bei X = 0 gefunden“ (Wert: Offset $05F0), „Die Laufwerkstabelle enthält 55 Laufwerke; die Endmarke steht in Slot 55“ und „Die Partitionstabelle wurde gelesen: n Partitionen“.

**Acceptance Scenarios**:

1. **Given** eine DHD-Datei wurde erfolgreich geöffnet, **When** der Benutzer den Reiter „Analyse“ wählt, **Then** zeigt das Log die Hauptschritte nummeriert in der Reihenfolge, in der die Anwendung sie ausgeführt hat; jeder Hauptschritt hat einen kurzen Titel und einen Ergebnissatz in einfacher Sprache.
2. **Given** ein Hauptschritt, **When** er angezeigt wird, **Then** stehen in einer eigenen Spalte die zugehörigen technischen Werte (z. B. Datei, Offset „$05E6–$05E7“, Rohbytes in Hex, Blocknummern), getrennt vom Text.
3. **Given** ein Hauptschritt mit Einzelentscheidungen (Datei-Suche, Laufwerkstabelle, Partitionstabelle, Anordnung), **When** der Benutzer ihn aufklappt, **Then** erscheint für jede Einzelentscheidung ein eigener Eintrag (z. B. „Slot 3: ID 0 / LUN 3, Start bei Block 172032 – übernommen“, „Slot 2: hinter der Endmarke – ignoriert“, „Partition 4 ‚GAMES‘, Typ Native, 65536 Blöcke – übernommen“).
4. **Given** ein Schritt, der etwas überspringt oder abbricht (z. B. keine Signatur gefunden → Konfigurationsblock, Laufwerkstabelle und Partitionstabelle werden nicht gelesen), **When** das Log angezeigt wird, **Then** sagt ein Eintrag ausdrücklich, dass und warum die folgenden Schritte entfallen.
5. **Given** die Datei wird geschlossen, **When** der Reiter „Analyse“ angezeigt wird, **Then** ist das Log leer und zeigt den Hinweis „Noch keine Datei geöffnet“.

---

### User Story 2 - Probleme auf einen Blick erkennen (Priority: P1)

Als Benutzer möchte ich, dass Hinweise und Fehler im Log farbig hervorgehoben sind und dass die Hauptschritte mit Problemen sofort auffallen, damit ich schnell sehe, wo eine Datei von der Erwartung abweicht.

**Why this priority**: Der Hauptnutzen des Logs ist die Fehlersuche bei unvollständigen oder fehlerhaften Images.

**Independent Test**: `test_data/drive56/drive56.dhd` öffnen (Ordner mit 56 Dateien), in dem einzelne LUN-Dateien fehlen bzw. gekürzt eingetragen sind: Die betroffenen Einzeleinträge sind als „Hinweis“ bzw. „Fehler“ markiert, und der zugehörige Hauptschritt zeigt die höchste Stufe seiner Einträge.

**Acceptance Scenarios**:

1. **Given** ein Eintrag, **When** angezeigt, **Then** hat er eine der Stufen „Info“, „Hinweis“ oder „Fehler“ mit eigenem Symbol und eigener Farbe (Fehler rot, Hinweis orange, Info neutral).
2. **Given** ein Hauptschritt enthält Einzeleinträge mit Hinweis oder Fehler, **When** er zugeklappt ist, **Then** zeigt er die höchste Stufe seiner Einträge und die Anzahl der Hinweise/Fehler (z. B. „2 Hinweise“).
3. **Given** dieselben Sachverhalte, die schon an anderer Stelle als Hinweis angezeigt werden (Datei fehlt, nicht in Laufwerkstabelle, gekürzt eingetragen, keine Endmarke, kein Vielfaches von 512 Byte, Partition reicht über das Dateiende, überlappende Partitionen, ungültige oder doppelte Slots), **When** das Log erzeugt wird, **Then** erscheinen sie im Log mit gleicher Aussage und passender Stufe.
4. **Given** Hauptschritte ohne Probleme, **When** das Log angezeigt wird, **Then** sind sie zugeklappt; Hauptschritte mit Fehler sind beim Anzeigen aufgeklappt.

---

### User Story 3 - Fehlgeschlagenes Öffnen verstehen (Priority: P2)

Als Benutzer möchte ich auch bei einem fehlgeschlagenen Öffnen im Log sehen, bis zu welchem Schritt die Anwendung gekommen ist und woran es lag, damit ich die Ursache beheben kann.

**Why this priority**: Ergänzt die Meldungsfenster um den genauen Ablauf, ist aber seltener als das normale Öffnen.

**Independent Test**: Eine LUN-Datei von `drive56` in einem anderen Prozess sperren und `drive56.dhd` öffnen: Das Meldungsfenster erscheint wie bisher; das Log zeigt die gefundenen Dateien, die erfolgreich gesperrten Dateien und als Fehler die Datei, die nicht gesperrt werden konnte, sowie „Die Sperren wurden wieder freigegeben; die Datei wurde nicht geöffnet“.

**Acceptance Scenarios**:

1. **Given** das Öffnen scheitert (falsche Endung, Datei existiert nicht, keine Datei, gesperrt, kein Zugriff), **When** der Benutzer den Reiter „Analyse“ wählt, **Then** zeigt das Log die ausgeführten Schritte bis zum Abbruch und als letzten Eintrag den Fehler mit derselben Aussage wie das Meldungsfenster.
2. **Given** vor dem fehlgeschlagenen Öffnen war eine andere Datei geöffnet, **When** das Öffnen scheitert, **Then** ersetzt das Log des Fehlversuchs das bisherige Log, und ein abschließender Eintrag sagt, dass weiterhin die bisherige Datei (mit Namen) angezeigt wird.
3. **Given** der Benutzer bricht den Dateiauswahldialog ab, **When** dies geschieht, **Then** bleibt das Log unverändert.

---

### User Story 4 - Vom Log zur Ansicht springen (Priority: P2)

Als Benutzer möchte ich von einem Log-Eintrag direkt zur betroffenen Stelle in den anderen Ansichten springen, damit ich die beschriebene Information dort sehe.

**Why this priority**: Komfortfunktion auf Basis von Story 1.

**Independent Test**: Mit `test_data/drive56.dhd` den Eintrag „Slot 3“ doppelklicken: Der Reiter „DevBlock“ wird aktiv, Slot 3 ist in der Laufwerksliste gewählt, und die Grafik zeigt den Datenträger 3 markiert.

**Acceptance Scenarios**:

1. **Given** ein Eintrag zu einem Slot der Laufwerkstabelle oder einem Feld des Konfigurationsblocks, **When** der Benutzer ihn doppelklickt oder „Anzeigen“ wählt, **Then** wechselt der obere Bereich zum Reiter „DevBlock“ und wählt dort den Slot bzw. das Feld (mit der bestehenden Hervorhebung im Hex-Dump und der Verknüpfung zur Grafik).
2. **Given** ein Eintrag zu einer Partition, **When** der Benutzer ihn doppelklickt, **Then** wechselt der obere Bereich zum Reiter „Partitionen“ und wählt die Partition (mit der bestehenden Auswahl in der Grafik).
3. **Given** ein Eintrag zu einem Datenträger bzw. einer Datei, **When** der Benutzer ihn doppelklickt, **Then** wird dessen Infobox in der Grafik markiert und sichtbar gemacht; der aktive Reiter bleibt „Analyse“.
4. **Given** ein Eintrag ohne zugehörige Stelle (z. B. „Datei gesperrt“), **When** der Benutzer ihn doppelklickt, **Then** passiert nichts, und Einträge mit Sprungziel sind von solchen ohne Ziel unterscheidbar (z. B. Symbol oder Tooltip „Doppelklick: anzeigen“).

---

### User Story 5 - Log weitergeben (Priority: P3)

Als Benutzer möchte ich das Log kopieren oder als Textdatei speichern, damit ich es z. B. in einem Forum oder einer Fehlermeldung weitergeben kann.

**Why this priority**: Nützlich, aber unabhängig von der Anzeige.

**Independent Test**: Nach dem Öffnen von `drive56.dhd` „Kopieren“ wählen und in einen Texteditor einfügen: Alle Hauptschritte und alle Einzeleinträge (auch zugeklappte) erscheinen eingerückt, mit Stufe, Text und Werten.

**Acceptance Scenarios**:

1. **Given** ein gefülltes Log, **When** der Benutzer „Kopieren“ wählt, **Then** steht das vollständige Log als Klartext in der Zwischenablage: eine Kopfzeile mit Dateiname, Datum und Uhrzeit des Öffnens, danach jeder Eintrag in einer Zeile mit Nummer, Stufe, Text und Werten; Einzeleinträge sind eingerückt, unabhängig davon, ob sie aufgeklappt sind.
2. **Given** ein gefülltes Log, **When** der Benutzer „Speichern …“ wählt und einen Dateinamen angibt, **Then** wird das Log als strukturierte Markdown-Datei (UTF-8) geschrieben; der vorgeschlagene Name ist „<Dateiname>_analyse.md“ im Ordner der DHD-Datei.
3. **Given** das Speichern scheitert (z. B. keine Schreibrechte), **When** dies geschieht, **Then** erscheint ein Meldungsfenster mit dem Grund, und die Anwendung läuft weiter.
4. **Given** das Log ist leer, **When** der Reiter angezeigt wird, **Then** sind „Kopieren“ und „Speichern …“ deaktiviert.

---

### Edge Cases

- Datei ohne CMD-HD-Signatur: Das Log nennt, an wie vielen Stellen (X = 0, 128, 256 …) gesucht wurde und bis zu welcher Position, und dass Konfigurationsblock, Laufwerkstabelle und Partitionstabelle deshalb nicht gelesen werden; die Dateien werden trotzdem als Datenträger angezeigt.
- Signatursuche mit vielen Kandidaten: Jede geprüfte Stelle erscheint als Einzeleintrag; bei mehr als 100 geprüften Stellen werden die erfolglosen zu einem Eintrag „Stellen X = … bis … geprüft, keine Signatur“ zusammengefasst.
- Laufwerkstabelle ohne Endmarke, doppelte Endmarke, ungültige oder doppelte ID/LUN, Ende vor Start: jeweils eigener Einzeleintrag mit der Entscheidung der Anwendung („ignoriert“, „Ende unbekannt“).
- Partitionstabelle mit fehlerhafter Verkettung, unerwartetem Dateiende oder ungültiger Lage: Das Log nennt den Sektor bzw. die Lage, an der abgebrochen wurde, und dass keine Partitionen angezeigt werden.
- Gelöschte Partitionseinträge (Typ $00) werden als „leer – übersprungen“ zusammengefasst je Sektor, nicht einzeln aufgeführt; eine ungültige Systempartition erscheint einzeln als „verworfen“ mit Grund.
- Erneutes Öffnen derselben Datei: Die Auswertung läuft erneut, und das Log wird neu erzeugt. Dateien werden dabei nicht neu gesucht oder gesperrt; das Log sagt, dass die beim ersten Öffnen gefundenen und gesperrten Dateien weiterverwendet werden.
- Ein Sprungziel existiert nicht mehr (z. B. Partition nicht in der Tabelle, weil die Partitionstabelle ungültig ist): Doppelklick bewirkt nichts.
- Die 55-Geräte-Grenze wird in keinem Text genannt (Spec 013 FR-017).
- Das Log liest die Dateien kein zweites Mal; es beschreibt genau die Auswertung, deren Ergebnis angezeigt wird (keine abweichenden Werte zwischen Log und Ansichten).

## Requirements *(mandatory)*

### Functional Requirements

**Rahmen**

- **FR-001**: Der obere Bereich des Hauptfensters MUST einen dritten Reiter „Analyse“ rechts neben „Partitionen“ und „DevBlock“ erhalten; nach dem Start und nach dem Öffnen bleibt der bisher aktive Reiter aktiv (kein automatischer Wechsel).
- **FR-001a**: Solange der Reiter „Analyse“ aktiv ist, MUST der obere Bereich 3/5 der verfügbaren Höhe erhalten (Grafik 2/5); bei „Partitionen“ und „DevBlock“ gilt die bisherige Höchsthöhe von 320 Pixel.
- **FR-002**: Der Reiter MUST eine Liste mit aufklappbaren Einträgen und den Spalten Nr., Stufe, Schritt (Text) und Werte zeigen, darüber eine Kopfzeile mit Dateiname sowie Datum und Uhrzeit des Öffnungsvorgangs und die Schaltflächen „Alle aufklappen“, „Alle zuklappen“, „Kopieren“ und „Speichern …“.
- **FR-003**: Das Log MUST bei jedem Öffnungsversuch (erfolgreich oder fehlgeschlagen, ausgenommen ein abgebrochener Dateidialog) neu erzeugt und beim Schließen geleert werden; es enthält immer nur den letzten Öffnungsversuch.
- **FR-004**: Das Log MUST nur lesend sein, die Dateien nicht verändern und keine zusätzliche Auswertung auslösen; seine Aussagen MUST aus derselben Auswertung stammen, deren Ergebnis die übrigen Ansichten zeigen.

**Inhalt der Hauptschritte** (in dieser Reihenfolge, soweit ausgeführt)

- **FR-005**: „Datei prüfen“: gewählte Datei mit vollem Pfad, Prüfung der Endung `.dhd`, Existenz und Dateigröße (Byte und benutzerfreundliche Einheit).
- **FR-006**: „Zugehörige LUN-Dateien suchen“: die Namensregel in einfacher Sprache (gleicher Name, Endung `.sIL` bzw. `.SIL` für ID I / LUN L) und je gefundener Datei ein Einzeleintrag mit Name, ID, LUN und Größe; die Anzahl geprüfter, aber nicht vorhandener Namen wird zusammengefasst.
- **FR-007**: „Dateien sperren“: je Datei ein Einzeleintrag „gesperrt“; bei einem Fehler der Grund und dass bereits gesetzte Sperren wieder freigegeben wurden.
- **FR-008**: „CMD-HD-Signatur suchen“: das Suchverfahren in einfacher Sprache (Prüfung alle 128 Blöcke an Position X·$200 + $05F0), je geprüfter Stelle ein Einzeleintrag (siehe Edge Cases zur Zusammenfassung) und das Ergebnis mit X, Offset in der Datei und relativer Position.
- **FR-009**: „Konfigurationsblock lesen“: gelesener Bereich (Offset und Länge) und die wichtigsten dekodierten Werte (Betriebssystem-Versionen, Geräteadresse, Standardpartition, Lage der Partitionstabelle) als Einzeleinträge.
- **FR-010**: „Laufwerkstabelle auswerten“: je Slot 0–55 ein Einzeleintrag mit Rohbyte, ID, LUN, Start und der Entscheidung („übernommen“, „Endmarke – Tabellenende bei Block n“, „hinter Endmarke – ignoriert“, „ungültige ID/LUN – ignoriert“, „doppelt (wie Slot k) – ignoriert“); Ergebnissatz mit Anzahl übernommener Laufwerke und Tabellenende.
- **FR-011**: „Partitionstabelle lesen“: Lage der Tabelle (aus $05E6–$05E7), je gelesenem Sektor ein Eintrag mit Offset und Verkettung (nächster Sektor bzw. „Ende der Kette“), je belegtem Eintrag ein Einzeleintrag mit Nummer, Name, Typ, Start, Größe und Entscheidung („übernommen“, „verworfen“ mit Grund, „reicht über das Dateiende“); Prüfung auf Überlappungen; Ergebnissatz mit Anzahl Partitionen bzw. Grund des Abbruchs.
- **FR-012**: „Datenträger anordnen“: je Datenträger ein Einzeleintrag mit Datei, ID/LUN, Start, eigenem Bereich, angezeigter Länge und der Begründung (aus Laufwerkstabelle, „nicht in Laufwerkstabelle – lückenlos dahinter angeordnet“, „Datei fehlt“, „gekürzt eingetragen“, „1 Block Lücke toleriert“, „bis zum Ende der letzten Partition verlängert“) sowie allen Hinweisen des Datenträgers.
- **FR-013**: „Partitionen den Datenträgern zuordnen“: je Partition, die über die Grenze eines Datenträgers reicht, ein Einzeleintrag mit den beteiligten Datenträgern; Ergebnissatz mit Anzahl Partitionen je Datenträger.
- **FR-014**: „Ergebnis“: Zusammenfassung (Anzahl Datenträger, Partitionen, Hinweise, Fehler) und welche Ansichten gefüllt wurden.
- **FR-015**: Wird ein Schritt übersprungen oder abgebrochen, MUST ein Eintrag den Grund nennen und die nicht ausgeführten Folgeschritte benennen.

**Sprache und Werte**

- **FR-016**: Jeder Eintrag MUST einen vollständigen deutschen Satz in einfacher Sprache enthalten, der ohne Kenntnis des DHD-Formats verständlich ist; Fachbegriffe (Slot, LUN, Partition, Signatur, Block) MUST beim ersten Auftreten im Log kurz erklärt werden (z. B. als Tooltip oder Nebensatz).
- **FR-017**: Technische Werte MUST in der Spalte „Werte“ stehen: Offsets relativ zum Beginn der CMD-HD vierstellig als „$xxxx“ bzw. Offsets in der Datei mit dem Präfix „Datei“ und mindestens sechs Hex-Stellen (z. B. „Datei $0005F0“), Rohbytes in Hex, Blocknummern dezimal (512-Byte-Blöcke), Größen zusätzlich in benutzerfreundlicher Einheit wie in der Grafikansicht.

**Stufen**

- **FR-018**: Jeder Eintrag MUST die Stufe „Info“, „Hinweis“ oder „Fehler“ haben, mit Symbol und Farbe (Fehler rot, Hinweis orange); ein Hauptschritt MUST die höchste Stufe seiner Einträge sowie die Anzahl der Hinweise und Fehler zeigen.
- **FR-019**: Alle Hinweise, die Grafik, Partitionstabelle oder DevBlock-Ansicht bereits anzeigen, MUST im Log mit gleicher Aussage erscheinen; Abbrüche (keine Signatur, ungültige Partitionstabelle, Öffnen gescheitert) sind „Fehler“, Abweichungen ohne Abbruch „Hinweis“.
- **FR-020**: Beim Füllen MUST jeder Hauptschritt mit Fehler aufgeklappt und jeder andere zugeklappt sein.

**Verknüpfung**

- **FR-021**: Einträge zu Slots oder Feldern des Konfigurationsblocks MUST per Doppelklick oder Kontextmenü „Anzeigen“ den Reiter „DevBlock“ aktivieren und dort das Element wählen.
- **FR-022**: Einträge zu Partitionen MUST den Reiter „Partitionen“ aktivieren und die Partition wählen.
- **FR-023**: Einträge zu Datenträgern MUST dessen Infobox in der Grafik markieren und sichtbar machen, ohne den Reiter zu wechseln.
- **FR-024**: Einträge mit Sprungziel MUST erkennbar sein: eine eigene Spalte „Anzeigen in“ nennt das Ziel als Link („→ DevBlock“, „→ Partitionen“, „→ Grafik“), über ihnen erscheint eine Hand als Mauszeiger, ein Hinweis über der Liste erklärt die Bedienung, und die Schaltfläche „Anzeigen“ ist nur bei einem gewählten Eintrag mit Ziel aktiv; der Tooltip enthält „Doppelklick: anzeigen“. Einträge ohne Ziel bewirken bei Doppelklick nichts.

**Weitergabe**

- **FR-025**: „Kopieren“ MUST das vollständige Log (alle Ebenen, unabhängig vom Aufklappzustand) als eingerückten Klartext mit Kopfzeile, Nummer, Stufe, Text und Werten in die Zwischenablage legen; auch Strg+C bei fokussierter Liste kopiert das vollständige Log.
- **FR-026**: „Speichern …“ MUST das Log als gut strukturierte Markdown-Datei (UTF-8) speichern: Kopf mit Datei, Zeitpunkt und Ergebnis, Übersichtstabelle der Schritte mit Sprungmarken, je Schritt eine Überschrift mit Stufe, Werten und Ergebnis sowie einer Tabelle der Einträge (Nr., Stufe, Eintrag, Werte), am Ende ein Abschnitt „Begriffe“. Vorschlag „<Dateiname>_analyse.md“ im Ordner der DHD-Datei; ohne Endung wird „.md“ ergänzt; Fehler beim Speichern MUST als Meldung angezeigt werden.
- **FR-027**: Bei leerem Log MUST „Kopieren“ und „Speichern …“ deaktiviert sein, und die Liste zeigt „Noch keine Datei geöffnet“.

### Key Entities *(include if feature involves data)*

- **Analyse-Log**: Ergebnis eines Öffnungsversuchs: Dateiname, Zeitpunkt, Erfolg/Fehlschlag, geordnete Liste von Hauptschritten.
- **Hauptschritt**: Nummer, Titel, Ergebnissatz, höchste Stufe, Zähler für Hinweise/Fehler, Einzeleinträge, optional „übersprungen“ mit Grund.
- **Log-Eintrag**: Nummer (z. B. „6.12“), Stufe, Text in einfacher Sprache, technische Werte, optional ein Sprungziel.
- **Sprungziel**: Verweis auf einen Slot oder ein Feld des Konfigurationsblocks, eine Partition oder einen Datenträger.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Bei `test_data/drive56.dhd` enthält das Log alle Hauptschritte von FR-005 bis FR-014, und die Laufwerkstabelle hat genau 56 Einzeleinträge (Slot 0–55), davon Slot 55 als „Endmarke“ mit Tabellenende 3160064; geprüft durch einen automatischen Test.
- **SC-002**: Bei `test_data/empty_x64sc_.dhd` zeigt das Log Slot 1 als Endmarke mit 8388607 und die Slots 2–55 als „hinter Endmarke – ignoriert“.
- **SC-003**: Jeder Hinweis, den die übrigen Ansichten für eine Testdatei zeigen, findet sich zu 100 % im Log wieder (automatischer Vergleich).
- **SC-004**: Ein Benutzer ohne Kenntnis des DHD-Formats kann nach dem Lesen des Logs innerhalb von 2 Minuten erklären, wie die Anwendung die Datenträger und Partitionen gefunden hat.
- **SC-005**: Bei einem fehlgeschlagenen Öffnen benennt das Log in 100 % der Fälle den Schritt und die Datei, an denen es scheiterte.
- **SC-006**: Das Öffnen der 56 Dateien von `test_data/drive56/` dauert mit dem Log weiterhin höchstens 2 Sekunden.
- **SC-007**: Der kopierte bzw. gespeicherte Text enthält dieselbe Anzahl Einträge wie das Log im Reiter.

## Assumptions

- Die Aussagen und Begriffe folgen den bestehenden Specs 006–016 und den Dokumenten in `docs/`; das Log fügt keine neue Auswertung hinzu, sondern beschreibt die bestehende.
- Die Sprungfunktionen nutzen die bestehenden Auswahl- und Markierungsfunktionen von Partitionstabelle, DevBlock-Ansicht und Grafik.
- Datums-/Zeitangaben verwenden das lokale Format des Systems.
- Tests mit `test_data/drive56/` werden übersprungen, wenn der Ordner fehlt.

## Out of Scope

- Verlauf über mehrere Öffnungsvorgänge oder über Programmneustarts hinweg
- Filtern oder Durchsuchen des Logs
- Export in andere Formate als Klartext (z. B. HTML, PDF)
- Ein Protokoll anderer Aktionen als des Öffnens (z. B. Auswahl, Schließen)
- Mehrsprachigkeit (nur Deutsch)
