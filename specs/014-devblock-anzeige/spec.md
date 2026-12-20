# Feature Specification: DevBlock-Anzeige

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-12

**Status**: Implemented

**Input**: User description: "DevBlock-Anzeige (Spec 014): Im Hauptfenster wird der obere Bereich zu Tabs „Partitionen“ und „DevBlock“. Der Tab DevBlock zeigt den kompletten CMD-HD-Konfigurationsblock X*$200+$0400–$05FF: Feldliste (System-Header, Laufwerkstabelle, Geräteparameter, Signatur), eine Laufwerksliste mit allen 56 Slots und einen Hex-Dump mit Hervorhebung. Die Auswahl eines Laufwerks ist mit der Grafikansicht verknüpft. Nur Anzeige, keine Bearbeitung."

## Abgelöst oder geändert durch

Spätere Specs haben einzelne Anforderungen dieser Spec abgelöst oder geändert. Der ursprüngliche Text unten bleibt unverändert stehen; es gilt die hier genannte neue Anforderung. Abgleich mit Code und Tests: `docs/SPEC_ABDECKUNG.md` (Stand 17.12.2026).

| Anforderung | Ursprünglich (kurz) | Abgelöst oder geändert durch | Was jetzt gilt |
|---|---|---|---|
| SC-001 | `drive56.dhd`: 56 Slots, Endmarke bei 3160064 | [Spec 024](../024-vice-mehrere-luns/spec.md) FR-011a | Geprüft an `viele_luns`. |
| SC-002 | `empty_x64sc_`: Endmarke in Slot 1 | [Spec 021](../021-vice-testdaten-generator/spec.md) FR-031 | Geprüft am Szenario `leer`. |

## Clarifications

### Session 2026-12-12

- Q: Wo erscheint die Anzeige? → A: Als Tab „DevBlock“ neben dem Tab „Partitionen“ im oberen Bereich; die Grafikansicht bleibt darunter sichtbar.
- Q: Welcher Bereich? → A: Der ganze Konfigurationsblock $0400–$05FF (System-Header und Hardware-Block).
- Q: Welche Slots zeigt die Laufwerksliste? → A: Immer alle 56 Slots (0–55), auch die hinter der Endmarke (grau).
- Q: Hex-Dump? → A: Ja, und die Bytes des gewählten Felds bzw. Laufwerks werden darin hervorgehoben.
- Q: Layout im Tab? → A: Links oben die Feldliste, links unten die Laufwerksliste, rechts der Hex-Dump.
- Q: Verknüpfung mit der Grafik? → A: Ja, in beide Richtungen: Die Auswahl eines Laufwerks markiert seine Datenträgerzeile und scrollt dorthin; ein Klick auf die Infobox eines Datenträgers wählt das Laufwerk in der Liste.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Alle Felder des Konfigurationsblocks sehen (Priority: P1)

Als Benutzer möchte ich nach dem Öffnen einer DHD-Datei im Tab „DevBlock“ alle Daten des Konfigurationsblocks dekodiert sehen (Betriebssystem-Einträge, Geräteparameter, Signatur, Zusammenfassung der Laufwerkstabelle), damit ich ein Image prüfen kann, ohne einen Hex-Editor zu öffnen.

**Why this priority**: Kern des Features; auch ohne Laufwerksliste und Hex-Dump liefert es einen Mehrwert.

**Independent Test**: `test_data/drive56.dhd` öffnen und den Tab „DevBlock“ wählen. Die Feldliste zeigt HD-DOS „1.92“ / „03/22/96“, GEOS-OS „2.00“ / „03/22/96“, Geräteadresse 10, Standardpartition 1, die Lage der Partitionstabelle, die Signatur „gültig“ sowie 55 Laufwerke mit der Endmarke in Slot 55 und dem Tabellenende 3160064.

**Acceptance Scenarios**:

1. **Given** eine DHD-Datei mit gefundener CMD-HD-Signatur ist geöffnet, **When** der Benutzer den Tab „DevBlock“ wählt, **Then** zeigt die Feldliste die Gruppen „System-Header“, „Laufwerkstabelle“, „Geräteparameter“ und „Signatur“, jedes Feld mit Offset (relativ zum Beginn der CMD-HD, z. B. „$05E1“), Rohbytes in Hex und dekodiertem Wert.
2. **Given** der System-Header, **When** er angezeigt wird, **Then** erscheinen für jeden der vier Betriebssystem-Einträge (n = 0–3, je 64 Byte) Zielseite, Seitenzahl, Lage, Prüfsumme, Version, Datum und die übrigen Bytes. Einträge, die nur aus $00 bestehen, werden als „leer“ zusammengefasst.
3. **Given** ein Byte oder Bytebereich ohne bekannte Bedeutung (z. B. $0400, $0406–$040F, $05E0), **When** die Feldliste angezeigt wird, **Then** erscheint er als eigenes Feld mit „unbekannt“. Bereiche, die laut Quellen $00 sein sollen, erscheinen als „reserviert“, und ein Wert ≠ $00 wird markiert. Jedes Byte von $0400–$05FF gehört damit zu genau einem Feld (die Laufwerkstabelle über die Laufwerksliste).
4. **Given** die Signatur $05F0–$05FF, **When** angezeigt, **Then** steht dort „gültig“ (stimmt mit dem Erkennungscode überein).
5. **Given** die Datei wird geschlossen, **When** der Tab „DevBlock“ angezeigt wird, **Then** ist er leer.

---

### User Story 2 - Laufwerke pro Slot als Liste (Priority: P1)

Als Benutzer möchte ich alle 56 Slots der Laufwerkstabelle als Liste sehen, je Slot mit ID, LUN, Start, Ende, Größe, zugehöriger Datei und Status, damit ich die Belegung und Fehler in der Tabelle erkenne.

**Why this priority**: Ausdrücklicher Wunsch („Laufwerksdaten pro Laufwerk in einer Liste“).

**Independent Test**: `test_data/drive56.dhd` öffnen: 56 Zeilen. Slot 0 ist ID 0 / LUN 0 mit Start 0 und der Datei `drive56.dhd`, Slot 54 ist ID 6 / LUN 6, Slot 55 ist „Endmarke“ mit Start 3160064. Bei `test_data/empty_x64sc_.dhd` ist Slot 1 die Endmarke mit 8388607, und die Slots 2–55 sind grau „hinter Endmarke“.

**Acceptance Scenarios**:

1. **Given** eine geöffnete DHD-Datei mit Signatur, **When** die Laufwerksliste angezeigt wird, **Then** hat sie für jeden Slot 0–55 eine Zeile mit Slot, Offset ($0500 + Slot), Rohbyte, ID (obere 4 Bit), LUN (untere 4 Bit), Start (24 Bit aus +$38/+$70/+$A8), Ende, Blöcke, Größe in benutzerfreundlicher Einheit, Datei, Dateigröße und Status.
2. **Given** ein Slot vor der Endmarke, **When** angezeigt, **Then** ist sein Ende der Start des folgenden Slots, und Blöcke = Ende − Start. Bei einem Ende ≤ Start bleiben Blöcke und Größe leer, und der Status nennt das Problem.
3. **Given** der erste Slot mit Rohbyte $FF, **When** angezeigt, **Then** hat er den Status „Endmarke“, sein Start heißt „Tabellenende“, und ID, LUN, Ende und Größe bleiben leer.
4. **Given** Slots hinter der Endmarke, **When** angezeigt, **Then** sind sie grau, haben den Status „hinter Endmarke (ignoriert)“ und zeigen trotzdem Rohbyte, ID, LUN und Start.
5. **Given** ein Slot vor der Endmarke mit ID > 6 oder LUN > 7 bzw. mit einer ID/LUN, die schon früher vorkam, **When** angezeigt, **Then** ist er rot mit dem Status „ungültige ID/LUN“ bzw. „doppelt (Slot k)“ und einem Tooltip, der erklärt, dass er ignoriert wird.
6. **Given** keiner der Slots 0–55 ist $FF, **When** angezeigt, **Then** ist Slot 55 rot mit dem Status „keine Endmarke“, und die Zusammenfassung der Laufwerkstabelle nennt „Ende unbekannt“.
7. **Given** ein gültiger Slot, **When** angezeigt, **Then** nennt die Spalte „Datei“ den Dateinamen des zugehörigen Datenträgers, die Dateigröße die tatsächliche Größe, und bei einer fehlenden Datei steht „fehlt“ (rot). Hinweise des Datenträgers aus Spec 012/013 erscheinen im Tooltip des Status.
8. **Given** eine LUN-Datei ohne Tabelleneintrag (z. B. `drive56.s67`), **When** die Liste angezeigt wird, **Then** folgt nach Slot 55 eine Zusatzzeile ohne Slot, Offset und Rohbyte, mit ID, LUN, angeordnetem Start, Datei, Dateigröße und dem Status „nicht in Laufwerkstabelle“.

---

### User Story 3 - Hex-Dump mit Hervorhebung (Priority: P2)

Als Benutzer möchte ich die Rohbytes $0400–$05FF als Hex-Dump sehen, wobei die Bytes des gewählten Felds oder Laufwerks hervorgehoben sind, damit ich die Dekodierung nachvollziehen kann.

**Why this priority**: Unterstützt die Prüfung, ist aber ohne Story 1/2 wenig nützlich.

**Independent Test**: In `drive56.dhd` Slot 1 wählen: Im Hex-Dump sind genau die Bytes bei $0501, $0539, $0571 und $05A9 hervorgehoben. Das Feld „Geräteadresse“ wählen: Nur $05E1 ist hervorgehoben.

**Acceptance Scenarios**:

1. **Given** ein geöffneter Block, **When** der Hex-Dump angezeigt wird, **Then** zeigt er 32 Zeilen à 16 Byte mit Adresse ($0400 … $05F0), Hex-Werten und einer ASCII-Spalte (nicht druckbare Zeichen als „.“), in einer Schrift mit fester Zeichenbreite.
2. **Given** der Benutzer wählt ein Feld in der Feldliste, **When** die Auswahl wechselt, **Then** werden genau die Bytes dieses Felds hervorgehoben (in der Hex- und der ASCII-Spalte), und der Dump scrollt zum ersten davon.
3. **Given** der Benutzer wählt einen Slot, **When** die Auswahl wechselt, **Then** werden das ID/LUN-Byte und die drei Startbytes (+$38, +$70, +$A8) hervorgehoben.
4. **Given** eine Gruppe (z. B. „System-Header“) oder eine Zusatzzeile ohne Slot ist gewählt, **When** die Auswahl wechselt, **Then** werden bei einer Gruppe alle Bytes ihrer Felder bzw. bei der Zusatzzeile keine Bytes hervorgehoben.
5. **Given** nichts ist gewählt, **When** angezeigt, **Then** ist nichts hervorgehoben.

---

### User Story 4 - Laufwerk und Grafik verknüpfen (Priority: P2)

Als Benutzer möchte ich zu einem Laufwerk aus der Liste direkt die Zeile in der Grafikansicht sehen und umgekehrt, damit ich Tabelle und Darstellung zusammen lesen kann.

**Why this priority**: Komfortfunktion auf Basis von Story 2.

**Independent Test**: Mit `test_data/drive56/` den Slot 40 wählen: Die Grafik scrollt zu „Datenträger 40“, und dessen Infobox ist markiert. Ein Klick auf die Infobox von Datenträger 3 wählt Slot 3 in der Liste.

**Acceptance Scenarios**:

1. **Given** der Benutzer wählt einen gültigen Slot oder eine Zusatzzeile, **When** die Auswahl wechselt, **Then** wird die Infobox des zugehörigen Datenträgers sichtbar markiert, und die Grafik scrollt so, dass die Zeile sichtbar ist.
2. **Given** der Benutzer wählt einen Slot ohne Datenträger (Endmarke, hinter Endmarke, ungültig, doppelt), **When** die Auswahl wechselt, **Then** wird keine Datenträgerzeile markiert.
3. **Given** der Benutzer klickt auf die Infobox eines Datenträgers, **When** der Klick erfolgt, **Then** wird diese markiert und in der Laufwerksliste der Slot bzw. die Zusatzzeile dieses Datenträgers gewählt und sichtbar gemacht, auch wenn gerade der Tab „Partitionen“ aktiv ist (der Tab wechselt dabei nicht).
4. **Given** eine Datenträgermarkierung, **When** eine Partition ausgewählt wird, **Then** bleiben beide Auswahlen voneinander unabhängig. Escape hebt wie bisher nur die Partitionsauswahl auf.
5. **Given** eine Datei wird geöffnet oder geschlossen, **When** dies geschieht, **Then** gibt es keine Datenträgermarkierung und keine Auswahl in der Laufwerksliste.

---

### Edge Cases

- Keine CMD-HD-Signatur gefunden: Der Tab „DevBlock“ zeigt nur den Hinweis „Kein CMD-HD-Konfigurationsblock gefunden“, keine Listen und keinen Dump. Die übrige Anzeige bleibt wie bisher.
- Die Datei endet innerhalb von $0400–$05FF (nur theoretisch, weil die Signatur bei $05F0 liegt): Es wird der gleiche Hinweis angezeigt, ohne Absturz.
- Doppelte Endmarke (z. B. `empty_x64sc_.dhd`, in dem auch Slot 2–55 $FF sind): Nur der erste $FF-Slot ist „Endmarke“, alle späteren sind „hinter Endmarke“.
- Slot 0 ist bereits $FF: Slot 0 ist die Endmarke, die `.dhd` erscheint als Zusatzzeile (ID 0 / LUN 0, nicht in Laufwerkstabelle).
- ID 0 / LUN 0 steht nicht in Slot 0: Die Datei `.dhd` gehört trotzdem zu dem Slot mit ID 0 / LUN 0.
- Ein Ende ≤ Start (fehlerhafte Tabelle): keine negative Größe; der Status lautet „Ende vor Start“ (rot).
- Ein ungültiger oder doppelter Slot liegt zwischen zwei gültigen: Das Ende des vorherigen gültigen Slots ist trotzdem der Start des direkt folgenden Slots (Lesart wie im Utility ADD DRIVE), auch wenn dieser ungültig ist.
- Die 55-Geräte-Grenze wird in keinem Text genannt (Spec 013 FR-017); der Begriff bleibt „Laufwerkstabelle“.
- Die Werte der Liste weichen nicht von der Grafik ab: Datei und Start einer Zusatzzeile entsprechen der Anordnung der Grafikansicht.

## Requirements *(mandatory)*

### Functional Requirements

**Rahmen**

- **FR-001**: Der obere Bereich des Hauptfensters MUST aus Tabs „Partitionen“ (die bisherige Partitionstabelle, unverändert) und „DevBlock“ bestehen; nach dem Start ist „Partitionen“ aktiv, und die Grafikansicht samt Legende bleibt darunter.
- **FR-002**: Der Tab „DevBlock“ MUST drei Bereiche haben: links oben die Feldliste, links unten die Laufwerksliste, rechts den Hex-Dump. Die Größen der Bereiche MUST sich mit der Maus verändern lassen.
- **FR-003**: Der Tab MUST nach dem Öffnen einer DHD-Datei mit Signatur gefüllt, ohne Signatur mit dem Hinweis „Kein CMD-HD-Konfigurationsblock gefunden“ versehen und nach dem Schließen geleert werden.
- **FR-004**: Alle Anzeigen MUST nur lesend sein; keine Datei wird verändert, und fehlerhafte Werte MUST ohne Absturz angezeigt werden.

**Feldliste**

- **FR-005**: Die Feldliste MUST als aufklappbare Gruppen mit den Spalten Feld, Offset, Roh (Hex) und Wert erscheinen; Offsets beziehen sich auf den Beginn der CMD-HD (X*$200) und werden als „$04xx“/„$05xx“ (Bereiche „$0402–$0403“) angegeben.
- **FR-006**: Gruppe „System-Header“: Für jeden OS-Eintrag n = 0–3 MUST eine Untergruppe („OS 0 – HD-DOS“, „OS 1 – GEOS-OS“, „OS 2“, „OS 3“) mit Zielseite (+$00, Hex), Seitenzahl (+$01, Anzahl 256-Byte-Seiten), Lage (+$02–$03, MSB, in 256-Byte-Sektoren ab X*$200), Prüfsumme (+$04–$05, Hex), unbekannt (+$06–$0F), Version (+$10–$17, ASCII ohne führende Leerzeichen), Datum (+$18–$1F, ASCII) und unbekannt (+$20–$3F) erscheinen. Ein Eintrag aus lauter $00 MUST als „leer“ beschriftet und zugeklappt sein.
- **FR-007**: Gruppe „Laufwerkstabelle“ MUST eine Zusammenfassung zeigen: Anzahl gültiger Laufwerke, Slot der Endmarke (oder „keine Endmarke“), Tabellenende in Blöcken und benutzerfreundlicher Einheit (oder „unbekannt“) sowie die Anzahl ungültiger, doppelter und ignorierter Slots.
- **FR-008**: Gruppe „Geräteparameter“ MUST zeigen: $05E0 unbekannt; $05E1 Standard-Geräteadresse (dezimal); $05E2 Standardpartition (dezimal); $05E3 Partitionsnummer (laut Quellen unklar, dezimal); $05E4 Geräteadresse bzw. Swap-Modus ($88 → „Swap 8“, $89 → „Swap 9“, sonst Geräteadresse dezimal); $05E5 Host-ID-Maske (gesetzte Bits als SCSI-ID, z. B. $80 → „ID 7“); $05E6–$05E7 Lage der Partitionstabelle (MSB, in 256-Byte-Sektoren, plus Byte-Offset ab X*$200); $05E8–$05EF reserviert.
- **FR-009**: Gruppe „Signatur“ MUST $05F0–$05F7 als Text („CMD HD“) und $05F8–$05FF als Hex zeigen und „gültig“ bzw. „ungültig“ angeben.
- **FR-010**: Felder mit unbekannter Bedeutung MUST „unbekannt“ zeigen; reservierte Felder mit einem Wert ≠ $00 MUST markiert (rot) werden. Außer der Laufwerkstabelle ($0500–$05DF) MUST jedes Byte von $0400–$05FF genau einem Feld zugeordnet sein.

**Laufwerksliste**

- **FR-011**: Die Laufwerksliste MUST immer 56 Zeilen für die Slots 0–55 haben, mit den Spalten Slot, Offset, Byte, ID, LUN, Start, Ende, Blöcke, Größe, Datei, Dateigröße und Status (Inhalte siehe User Story 2).
- **FR-012**: Status-Regeln, geprüft in dieser Reihenfolge: hinter dem ersten $FF → „hinter Endmarke (ignoriert)“ (grau); erster $FF → „Endmarke“; Slot 55 ohne vorherige Endmarke und ≠ $FF → „keine Endmarke“ (rot); ID > 6 oder LUN > 7 → „ungültige ID/LUN“ (rot); ID/LUN schon in einem früheren Slot → „doppelt (Slot k)“ (rot); Ende ≤ Start → „Ende vor Start“ (rot); Datei fehlt → „Datei fehlt“ (rot); sonst „ok“. Rote Zeilen MUST einen erklärenden Tooltip haben.
- **FR-013**: Das Ende von Slot k MUST der Start von Slot k + 1 sein (für Slot 55, die Endmarke und Slots hinter ihr leer); die Bedeutung der Werte für die Anordnung bleibt wie in Spec 012/013 (die Liste zeigt Rohwerte, die Grafik deren Auswertung).
- **FR-014**: Für jeden Datenträger der Grafikansicht ohne Tabelleneintrag MUST nach Slot 55 eine Zusatzzeile mit Status „nicht in Laufwerkstabelle“ erscheinen, deren Start der Anordnung der Grafikansicht entspricht.
- **FR-015**: Die Spalte Datei MUST für gültige Slots und Zusatzzeilen den Dateinamen des Datenträgers zeigen; Hinweise des Datenträgers (Spec 012/013) MUST im Tooltip der Zeile erscheinen.
- **FR-016**: Die Liste MUST Einfachauswahl ganzer Zeilen erlauben und sonst nur lesend sein (kein Sortieren, kein Bearbeiten).

**Hex-Dump**

- **FR-017**: Der Hex-Dump MUST $0400–$05FF als 32 Zeilen à 16 Byte mit Adresse, Hex-Werten und ASCII-Spalte in fester Zeichenbreite zeigen und nur lesend sein.
- **FR-018**: Die Auswahl eines Felds, einer Gruppe oder eines Slots MUST die zugehörigen Bytes in Hex- und ASCII-Spalte hervorheben und zum ersten Byte scrollen; Slots heben ID/LUN-Byte und die drei Startbytes hervor, die Zusatzzeilen nichts. Gleichzeitig ist höchstens eine Auswahl (Feldliste oder Laufwerksliste) aktiv; die Auswahl in der einen Liste hebt die in der anderen auf.

**Verknüpfung mit der Grafik**

- **FR-019**: Die Auswahl eines Slots oder einer Zusatzzeile mit Datenträger MUST dessen Infobox in der Grafik markieren und zur Zeile scrollen; ohne Datenträger MUST keine Infobox markiert sein.
- **FR-020**: Ein Klick auf die Infobox eines Datenträgers MUST diese markieren und den zugehörigen Slot bzw. die Zusatzzeile in der Laufwerksliste wählen und sichtbar machen, ohne den aktiven Tab zu wechseln.
- **FR-021**: Datenträgermarkierung und Partitionsauswahl MUST voneinander unabhängig sein; Escape hebt nur die Partitionsauswahl auf. Öffnen und Schließen MUST die Datenträgermarkierung aufheben.

### Key Entities *(include if feature involves data)*

- **Konfigurationsblock**: 512 Byte ab X*$200 + $0400; besteht aus dem System-Header ($0400–$04FF) und dem Hardware-Block ($0500–$05FF).
- **OS-Eintrag**: 64 Byte im System-Header (n = 0–3) mit Zielseite, Seitenzahl, Lage, Prüfsumme, Version, Datum.
- **Feld**: Name, Gruppe, Offset, Länge, Rohbytes, dekodierter Wert, Markierung (unbekannt/reserviert/Fehler).
- **Slot**: Nummer 0–55, Rohbyte, ID, LUN, Start, Ende, Status, zugehöriger Datenträger (optional), Positionen seiner Bytes.
- **Zusatzzeile**: Datenträger ohne Tabelleneintrag mit angeordnetem Start.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Bei `test_data/drive56.dhd` zeigt der Tab in 100 % der Prüfungen 56 Slot-Zeilen, davon 55 mit „ok“ oder „Datei fehlt“ und Slot 55 als „Endmarke“ mit Start 3160064; Geräteadresse 10, Standardpartition 1, HD-DOS 1.92 und GEOS-OS 2.00 werden angezeigt.
- **SC-002**: Bei `test_data/empty_x64sc_.dhd` ist Slot 1 die Endmarke mit 8388607, und die Slots 2–55 sind grau als „hinter Endmarke (ignoriert)“ markiert.
- **SC-003**: Jedes Byte von $0400–$05FF lässt sich über die Feldliste oder die Laufwerksliste erreichen (kein Byte ohne Zuordnung), geprüft durch einen automatischen Test.
- **SC-004**: Ein Benutzer findet zu einem beliebigen Slot innerhalb von 5 Sekunden die zugehörigen Bytes im Hex-Dump und die Zeile in der Grafik.
- **SC-005**: Das Öffnen der 56 Dateien von `test_data/drive56/` dauert mit dem neuen Tab weiterhin höchstens 2 Sekunden.

## Assumptions

- Die Bedeutung der Felder folgt [VICE-Handbuch, Abschnitt 17.12 „The DHD disk image format“](https://vice-emu.sourceforge.io/vice_17.html#SEC440) und Kap. 4.2/5 aus `docs/cbmHDscsi64_Forum64_KI Zusammenfassung.md`; wo diese widersprüchlich oder unsicher sind ($05E3, $05E4), wird der Rohwert angezeigt und die Deutung als „vermutlich“ gekennzeichnet.
- Die Zuordnung Slot → Datenträger erfolgt über ID/LUN; die Anordnung und Hinweise der Datenträger stammen unverändert aus Spec 012/013.
- Die Größe in benutzerfreundlicher Einheit verwendet dieselbe Formatierung wie die Grafikansicht.
- Tests mit `test_data/drive56/` werden übersprungen, wenn der Ordner fehlt.

## Out of Scope

- Bearbeiten oder Schreiben des Konfigurationsblocks
- Prüfen der OS-Prüfsummen gegen die geladenen Daten
- Konfigurationsblöcke in LUN-Dateien (eigenständige Wechselmedien)
- Anzeige der Partitionstabelle als Hex-Dump
- Kopieren oder Exportieren des Dumps
