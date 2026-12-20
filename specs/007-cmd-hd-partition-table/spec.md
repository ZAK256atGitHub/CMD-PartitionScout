# Feature Specification: CMD-HD-Partitionstabelle einlesen

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-09

**Status**: Implemented

**Input**: User description: "Nach dem Finden des CMD-HD-Bereichs soll die Anwendung die CMD-HD-Partitionstabelle bestimmen und vollständig aus verketteten Partitionstabellen-Sektoren einlesen. Partitionstyp, Name, Startposition, Größe und Rohdaten werden intern gespeichert. Ungültige Einträge werden verworfen. Keine grafische Darstellung."

## Abgelöst oder geändert durch

Spätere Specs haben einzelne Anforderungen dieser Spec abgelöst oder geändert. Der ursprüngliche Text unten bleibt unverändert stehen; es gilt die hier genannte neue Anforderung. Abgleich mit Code und Tests: `docs/SPEC_ABDECKUNG.md` (Stand 17.12.2026).

| Anforderung | Ursprünglich (kurz) | Abgelöst oder geändert durch | Was jetzt gilt |
|---|---|---|---|
| FR-013 | ungültige oder außerhalb der Datei liegende Einträge verwerfen | [Spec 009](../009-fix-partitionstabelle-referenz/spec.md) FR-004, FR-006 | Einträge, deren Datenbereich hinter dem Dateiende liegt, bleiben erhalten; die übrigen Einleseregeln gelten unverändert. |
| FR-016 | keine grafische Darstellung der Partitionen | [Spec 008](../008-partitions-tabellenansicht/spec.md) FR-001; [Spec 010](../010-partitionen-grafikansicht/spec.md) FR-001 | Die Partitionen erscheinen in einer Tabelle (Spec 008) und als Blöcke in der Grafik (Spec 010). Die Dateien werden weiter nicht verändert (Spec 010 FR-019). |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Position der Partitionstabelle bestimmen (Priority: P1)

Als Benutzer möchte ich, dass die Anwendung aus dem gefundenen CMD-HD-Konfigurationsblock die Position der Partitionstabelle bestimmt, damit der Einlesevorgang an der korrekten Stelle beginnt.

**Why this priority**: Die Tabellenposition ist die Grundlage für jede weitere Partitionserkennung.

**Independent Test**: Eine Testdatei mit bekanntem CMD-HD-Konfigurationsblock und bekanntem `$E6-$E7`-Tabellenoffset bereitstellen und die berechnete Position prüfen.

**Acceptance Scenarios**:

1. **Given** eine CMD-HD-Startposition ist bereits intern verfügbar, **When** der Konfigurationsblock ausgewertet wird, **Then** wird die Partitionstabellenposition aus dem dokumentierten `$E6-$E7`-Feld bestimmt.
2. **Given** das `$E6-$E7`-Feld enthält einen gültigen Offset in CMD-Sektoren, **When** die Position berechnet wird, **Then** wird der SCSI-Block- beziehungsweise Byteoffset gemäß der Dokumentation exakt ermittelt.
3. **Given** das Feld enthält einen ungültigen oder nicht vollständig lesbaren Wert, **When** die Position ausgewertet wird, **Then** wird keine Tabelle eingelesen und keine Partition gespeichert.

---

### User Story 2 - Verkettete Partitionstabellen-Sektoren einlesen (Priority: P1)

Als Benutzer möchte ich, dass die Anwendung der Verkettung aller Partitionstabellen-Sektoren folgt und die vollständige Tabelle rekonstruiert, damit keine gültigen Partitionen fehlen.

**Why this priority**: Die Partitionstabelle kann aus mehreren verketteten 256-Byte-Sektoren bestehen und muss vollständig ausgewertet werden.

**Independent Test**: Eine verkettete Testtabelle mit zwei oder mehr Sektoren erzeugen und prüfen, dass alle gültigen Einträge in ihrer ursprünglichen Reihenfolge gespeichert werden.

**Acceptance Scenarios**:

1. **Given** die Tabellenposition ist gültig, **When** der erste 256-Byte-Sektor eingelesen wird, **Then** werden alle acht möglichen 32-Byte-Einträge ausgewertet.
2. **Given** ein Sektor enthält eine gültige Verkettung zum nächsten Sektor, **When** die Verkettung ausgewertet wird, **Then** wird der nächste Tabellen-Sektor eingelesen.
3. **Given** ein Sektorkennzeichen zeigt das Ende der Verkettung an, **When** der letzte gültige Sektor ausgewertet wurde, **Then** endet das Einlesen.
4. **Given** mehrere Sektoren gehören zur Tabelle, **When** die Einträge rekonstruiert werden, **Then** bleibt ihre ursprüngliche Reihenfolge erhalten.

---

### User Story 3 - Partitionseinträge intern speichern (Priority: P1)

Als Benutzer möchte ich, dass gültige Partitionseinträge intern mit Typ, Name, Start, Größe und Rohdaten gespeichert werden, damit spätere Features darauf zugreifen können.

**Why this priority**: Die Internalisierung der Partitionen ist das Hauptziel des Features und ermöglicht spätere Darstellungen oder Partitionenaktionen.

**Independent Test**: Einen gültigen Satz verschiedener Partitionseinträge einlesen und Typ, Name, Start, Größe, Systemkennzeichnung und Rohdaten prüfen.

**Acceptance Scenarios**:

1. **Given** ein Partitionseintrag ist vollständig und gültig, **When** er ausgewertet wird, **Then** werden Typ, Name, Startposition und Größe übernommen.
2. **Given** ein Eintrag bezeichnet Partition 0, **When** er gespeichert wird, **Then** wird die Partition zusätzlich als Systempartition gekennzeichnet.
3. **Given** ein gültiger Eintrag wird gespeichert, **When** die Datenstruktur erstellt wird, **Then** werden die ursprünglichen 32 Rohbytes zusätzlich gespeichert.
4. **Given** ein Eintrag ist unvollständig, ungültig oder weist eine ungültige Position auf, **When** er ausgewertet wird, **Then** wird er nicht als Partition übernommen.

---

### User Story 4 - Fehler stabil behandeln (Priority: P2)

Als Benutzer möchte ich, dass Fehler beim Einlesen die Anwendung nicht stören oder teilweise falsche Daten hinterlassen, damit bestehende CMD-HD-Daten erhalten bleiben.

**Why this priority**: Beschädigte oder unerwartete Daten dürfen weder Abstürze noch teilweises Einlesen erzeugen.

**Independent Test**: Tabellen mit ungültiger Verkettung, Dateiende, beschädigten Einträgen und ungültigen Startgrößen einlesen und prüfen, dass keine partiellen Partitionen gespeichert werden.

**Acceptance Scenarios**:

1. **Given** die Tabellenposition ist ungültig oder außerhalb der Datei, **When** das Einlesen startet, **Then** werden keine Partitionen gespeichert und die Anwendung bleibt bedienbar.
2. **Given** die Verkettung führt zu einem unerwarteten Dateiende, **When** das Einlesen abgebrochen wird, **Then** werden bereits erkannte CMD-HD-Daten erhalten und keine Teilpartition dargestellt oder gespeichert.
3. **Given** ein Partitionseintrag ist beschädigt, **When** die Tabelle ausgewertet wird, **Then** wird nur dieser Eintrag verworfen und kein abstraktes oder unvollständiges Ergebnis gespeichert.
4. **Given** ein Fehler tritt auf, **When** die bestehende Datenträgerdarstellung geprüft wird, **Then** bleibt sie sichtbar und unverändert.

---

### Edge Cases

- Eine leere oder `0x00`-Partitionstabelle darf keine Partitionen erzeugen.
- Ein Sektor, dessen Verkettungsbytes nicht gültig oder nicht vollständig sind, darf nicht weiter verfolgt werden.
- Eine Schleifenverkettung muss erkannt und ohne unendliche Wiederholung beendet werden.
- Die Rohdaten eines Eintrags müssen auch bei ungültigem Text oder Typ erhalten bleiben können, dürfen aber keinen gültigen Partitionseintrag erzeugen.
- Eine gültige Systempartition muss Partitionsnummer 0 oder dokumentierte Systemkennzeichnung tragen und an `X*$200` beginnen.
- SCSI-Blöcke und CMD-Sektoren müssen getrennt interpretiert werden.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Die Anwendung MUST die bereits erkannte CMD-HD-Startposition als Grundlage für die Partitionstabellenerkennung verwenden.
- **FR-002**: Die Anwendung MUST den Konfigurationsblock bei der CMD-HD-Startposition lesen und das Dokumentfeld für die Partitionstabellenposition auswerten.
- **FR-003**: Das `$E6-$E7`-Feld MUST als MSB-Wert interpretiert werden und die Offsetangabe in CMD-Sektoren enthalten.
- **FR-004**: Die berechnete Tabellenposition MUST intern gespeichert werden.
- **FR-005**: Die Partitionstabelle MUST aus verketteten 256-Byte-Tabellensektoren rekonstruiert werden.
- **FR-006**: Jeder Tabellensektor MUST maximal acht Partitionseinträge zu je 32 Byte enthalten.
- **FR-007**: Die Verkettungsfelder der ersten zwei Byte eines Tabellensektors MUST ausgewertet werden.
- **FR-008**: Das Einlesen MUST enden, wenn kein weiterer gültiger Tabellen-Sektor entsprechend der Dokumentation verkettet ist.
- **FR-009**: Die ursprüngliche Reihenfolge aller gültigen Partitionseinträge über alle Tabellen-Sektoren hinweg MUST erhalten bleiben.
- **FR-010**: Jeder gültige Eintrag MUST Partitionstyp, Partitionsname, Partitionsstartposition, Partitionsgröße und 32 Byte Rohdaten enthalten.
- **FR-011**: Die Partitionsgröße und Startposition MUST in den dokumentierten Einheiten interpretiert werden.
- **FR-012**: Partition 0 MUST als Systempartition erkannt und gekennzeichnet werden.
- **FR-013**: Ungültige, unvollständige oder außerhalb der Datei liegende Partitionseinträge MUST verworfen werden.
- **FR-014**: Bei einem Fehler des Tabellenlesens MUST keine teilweise Partitionseintragsliste als erfolgreich gespeichert werden.
- **FR-015**: Bei Fehlern MUST die bestehende CMD-HD-Signatur, Datenträgerdarstellung und Anwendungbedienbarkeit erhalten bleiben.
- **FR-016**: Das Feature MUST keine Partitionen grafisch darstellen oder DHD-Dateien verändern.

### Key Entities *(include if feature involves data)*

- **Partitionstabellenposition**: Dokumentierter Offset des ersten Partitionstabellen-Sektors relativ zur CMD-HD-Struktur.
- **Partitionstabellen-Sektor**: 256-Byte-Sektor mit Verkettungsinformationen und acht Partitionseintrags-Slots.
- **Partitionseintrag**: Repräsentiert Typ, Name, Start in SCSI-Blöcken, Größe in SCSI-Blöcken und 32 Rohbytes.
- **Partitionstabellen-Ergebnis**: Geordnete Liste gültiger Partitionen plus Status und Fehlerzustand.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Bei gültiger Konfiguration wird die Tabellenposition in 100 % der Tests korrekt aus `$E6-$E7` bestimmt.
- **SC-002**: Bei verketteten Tabellen-Sektoren werden in 100 % der Tests alle gültigen Sektoren und Einträge in Reihenfolge eingelesen.
- **SC-003**: Partition 0 wird in 100 % der gültigen Tests als Systempartition gekennzeichnet.
- **SC-004**: Name, Typ, Start und Größe stimmen in 100 % der gültigen Einträge mit den dokumentierten Bytes überein.
- **SC-005**: Ungültige oder unvollständige Einträge werden in 100 % der Fehlerfälle verworfen.
- **SC-006**: Bei Dateiende, Schleife oder ungültiger Verkettung wird keine Teilpartitionenliste erfolgreich gespeichert.
- **SC-007**: Die bestehende Datenträgerdarstellung und Fensterbedienbarkeit bleiben in 100 % der Fehlerprüfungen unverändert.

## Assumptions

- Die CMD-HD-Startposition ist bereits als absoluter oder dokumentierter Offset bekannt.
- Das `$E6-$E7`-Feld enthält einen in CMD-Sektoren angegebenen Tabellenoffset relativ zur CMD-HD-Struktur.
- Ein Tabellensektor ist 256 Byte groß und enthält acht Einträge zu je 32 Byte.
- Die Dokumentationsfelder für Start und Größe werden als MSB-kodierte SCSI-Blöcke interpretiert.
- Die Partitionstypwerte werden nach der Dokumentation als enumartige Werte behandelt.
- Kein UI-Verhalten oder keine Partitionendarstellung wird in diesem Feature verändert.

## Out of Scope

- Grafische Partitionendarstellung
- Laufwerksbuchstaben oder Dateisysteme
- Partitionserstellung oder Löschung
- Auswertung des Partitionsinhalts
- Änderungen an DHD-Dateien
- Änderungen an der bestehenden Datenträgerdarstellung
