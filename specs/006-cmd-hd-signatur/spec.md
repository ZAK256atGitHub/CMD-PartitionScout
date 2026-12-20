# Feature Specification: CMD-HD-Signatur in DHD-Dateien erkennen

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-09

**Status**: Implemented

**Input**: User description: "Nach dem Öffnen einer DHD-Datei soll die exakte Position des CMD-HD-Bereichs anhand der dokumentierten CMD-HD-Signatur ermittelt werden. Die Suche beginnt bei X=0 und untersucht jeweils den Konfigurationsblock bei X+2 gemäß dem Verhalten des originalen CMD-HD-ROMs. Bei keinem Treffer wird X um 128 Blöcke erhöht. Die gefundene Position wird intern gespeichert und als rote vertikale Linie in der Datenträgerdarstellung dargestellt."

## Abgelöst oder geändert durch

Spätere Specs haben einzelne Anforderungen dieser Spec abgelöst oder geändert. Der ursprüngliche Text unten bleibt unverändert stehen; es gilt die hier genannte neue Anforderung. Abgleich mit Code und Tests: `docs/SPEC_ABDECKUNG.md` (Stand 17.12.2026).

| Anforderung | Ursprünglich (kurz) | Abgelöst oder geändert durch | Was jetzt gilt |
|---|---|---|---|
| FR-005 | Suche bis zum Treffer oder Dateiende | [Spec 026](../026-vice-altes-system/spec.md) FR-011 | Die Suche läuft nach der gewählten (ersten) Signatur bis zum Dateiende weiter; jede weitere Signatur erscheint als Hinweis. |
| FR-016 | keine Partitionen auswerten | [Spec 007](../007-cmd-hd-partition-table/spec.md) FR-001, FR-005 | Ab der gefundenen Startposition wird die Partitionstabelle gelesen. |
| SC-007 | keine Partitionen aus der Signatursuche | [Spec 007](../007-cmd-hd-partition-table/spec.md) | Wie FR-016. |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - CMD-HD-Bereich erkennen (Priority: P1)

Als Benutzer möchte ich beim Öffnen einer DHD-Datei, dass die Anwendung den Beginn des CMD-HD-Bereichs mit dem originalen CMD-HD-ROM-Verfahren erkennt, damit der Startpunkt zuverlässig und fachlich korrekt bestimmt wird.

**Why this priority**: Die exakte Suche ist der zentrale fachliche Zweck dieses Features und Grundlage für die spätere grafische Markierung.

**Independent Test**: Eine DHD-Datei mit einer Signatur an einer gültigen Kandidatenposition erstellen und prüfen, dass das Verfahren den exakten Byteoffset zurückliefert.

**Acceptance Scenarios**:

1. **Given** eine DHD-Datei wird geöffnet, **When** die Suche beginnt, **Then** wird zuerst `X=0` verwendet.
2. **Given** `X=0` ist gesetzt, **When** der zugehörige Konfigurationsblock geprüft wird, **Then** wird die Signatur bei der in der Dokumentation beschriebenen Position gesucht.
3. **Given** die Signatur wird an einem Kandidaten nicht gefunden, **When** der nächste Suchschritt erfolgt, **Then** wird `X` exakt um 128 Blöcke erhöht.
4. **Given** eine gültige Signatur wird gefunden, **When** die Suche endet, **Then** wird der absolute Byteoffset des ersten Signaturbytes intern gespeichert.
5. **Given** das Dateiende wird erreicht oder ein Lesen nicht möglich ist, **When** kein Treffer existiert, **Then** endet die Suche ohne Absturz und ohne Markierung.

---

### User Story 2 - CMD-HD-Position grafisch markieren (Priority: P1)

Als Benutzer möchte ich die gefundene CMD-HD-Position als rote vertikale Linie in der Datenträgerdarstellung sehen, damit der relative Bereich direkt erkenntbar ist.

**Why this priority**: Die sichtbare Markierung macht die intern bestimmte Position nutzbar und prüfbar.

**Independent Test**: Eine Datei mit bekannter Größe und Signatur an 25 beziehungsweise 50 Prozent der Dateigröße öffnen und die relative Linienposition prüfen.

**Acceptance Scenarios**:

1. **Given** eine gültige CMD-HD-Signatur wurde gefunden, **When** die Datenträgerdarstellung aktualisiert wird, **Then** wird im rechten grafischen Bereich eine vertikale rote Linie dargestellt.
2. **Given** die Signatur befindet sich bei 50 Prozent der Dateigröße, **When** die Linie berechnet wird, **Then** wird sie in der Mitte der grafischen Fläche dargestellt.
3. **Given** die Signatur befindet sich bei 25 Prozent der Dateigröße, **When** die Linie berechnet wird, **Then** wird sie bei 25 Prozent der Grafikbreite dargestellt.
4. **Given** das Hauptfenster wird vergrößert oder verkleinert, **When** die Grafikfläche neu berechnet wird, **Then** bleibt die Linie proportional zur Dateigröße korrekt positioniert.

---

### User Story 3 - Ungültige oder zu kleine Dateien ohne Markierung behandeln (Priority: P2)

Als Benutzer möchte ich beim Öffnen einer ungültigen DHD-Datei weiterhin die Anwendung bedienen können, damit eine fehlende Signatur keinen Fehlerzustand oder Absturz verursacht.

**Why this priority**: Ungültige Dateien sind ein wichtiger Fehlerfall und dürfen das bestehende Hauptfenster nicht beeinträchtigen.

**Independent Test**: Dateien ohne Signatur, zu kleine Dateien und beschädigte Dateien öffnen und prüfen, dass keine Linie erscheint und die Darstellung erhalten bleibt.

**Acceptance Scenarios**:

1. **Given** eine Datei enthält keine gültige Signatur, **When** die Suche das Dateiende erreicht, **Then** wird keine rote Linie dargestellt.
2. **Given** eine Datei ist kleiner als der kleinste mögliche Kandidatenbereich, **When** die Suche durchgeführt wird, **Then** endet die Suche ohne Absturz und ohne Linie.
3. **Given** eine Datei kann nicht gelesen werden oder ist beschädigt, **When** die Signaturprüfung ausgeführt wird, **Then** bleibt die bestehende Datenträgerdarstellung sichtbar.

---

### Edge Cases

- Die Suche darf bei `X=0` nicht bei Byte 0 beginnen; sie prüft den dokumentierten Konfigurationsblock bei `X+2`.
- Kandidatenpositionen dürfen nicht außerhalb der Datei liegen.
- Eine teilweise vorhandene Signatur am Dateiende darf nicht als Treffer gelten.
- Bei wiederholtem Öffnen darf nur die zuletzt ausgewählte Datei intern markiert werden.
- Beim Schließen einer Datei muss die interne Position zurückgesetzt werden und keine Linie verbleiben.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Die Anwendung MUST beim Öffnen einer DHD-Datei die CMD-HD-Signatur ausschließlich mit dem dokumentierten ROM-Suchverfahren ermitteln.
- **FR-002**: Die Suche MUST bei `X=0` beginnen.
- **FR-003**: Für jeden Kandidaten MUST die Signatur am Konfigurationsblock an Position `X+2` geprüft werden.
- **FR-004**: Wird der Kandidatenblock nicht validiert, MUST `X` exakt um 128 Blöcke erhöht werden.
- **FR-005**: Die Suche MUST fortgesetzt werden, bis die Signatur gefunden oder das Dateiende erreicht wird.
- **FR-006**: Die Signatur MUST exakt den 16 Byte entsprechen: `43 4D 44 20 48 44 20 20 8D 03 88 8E 02 88 EA 60`.
- **FR-007**: Bei einem Treffer MUST der absolute Byteoffset der Signatur intern gespeichert werden.
- **FR-008**: Bei keinem Treffer oder beschädigtem Lesen MUST keine Position gespeichert werden.
- **FR-009**: Der absolute Byteoffset MUST relativ zur tatsächlichen Dateigröße in einen Anteilswert zwischen 0 und 1 umgerechnet werden.
- **FR-010**: Die Datenträgerdarstellung MUST bei erfolgreicher Erkennung eine vertikale rote Linie im rechten grafischen Bereich anzeigen.
- **FR-011**: Die rote Linie MUST proportional zur Dateigröße positioniert werden, das heißt `relative_position = gefundenes_byte_offset / tatsächliche_dateigröße`.
- **FR-012**: Die Linieposition MUST bei Fenstergrößenänderungen neu berechnet werden.
- **FR-013**: Bei keinem Treffer, Dateiende oder zu kleiner Datei MUST keine rote Linie dargestellt werden.
- **FR-014**: Beim Schließen der Datei MUST die gespeicherte CMD-HD-Position zurückgesetzt werden.
- **FR-015**: Das Feature MUST bestehende Datenträgerdarstellung, Fenstergröße und Bedienbarkeit unverändert lassen.
- **FR-016**: Das Feature MUST keine Partitionen, Volumes, Dateisysteme oder DHD-Dateiinhalte interpretieren.

### Key Entities *(include if feature involves data)*

- **CMD-HD-Suchposition**: Der Suchzustand mit `X`, Kandidatenlba und gefundenem absolutem Byteoffset.
- **CMD-HD-Signatur**: Die festgelegte 16-Byte-Sequenz.
- **Relative CMD-HD-Position**: Anteil des gefundenen Byteoffsets an der tatsächlichen Dateigröße.
- **CMD-HD-Markierung**: Eine rote vertikale Linie innerhalb des rechten grafischen Platzhalterbereichs.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In 100 % der Testdateien wird der erste gültige Kandidat mit dem ROM-Verfahren gefunden.
- **SC-002**: Bei keiner Signatur wird das Dateiende erreicht oder ein definierter Lesefehler geliefert, ohne Absturz oder Markierung.
- **SC-003**: Bei 50 Prozent Dateiposition wird die Linie in 50 Prozent der rechten Grafikbreite dargestellt.
- **SC-004**: Bei 25 Prozent Dateiposition wird die Linie in 25 Prozent der rechten Grafikbreite dargestellt.
- **SC-005**: Nach mindestens zwei Fenstergößen bleibt die relative Linienposition innerhalb eines Pixel-Toleranzbereiches identisch.
- **SC-006**: Beim Schließen oder bei ungültigem Dateizustand wird in 100 % der Prüfungen keine rote Linie angezeigt.
- **SC-007**: Keine Partitionen, Dateisysteme oder Volumes werden als Ergebnis der Signatursuche ausgegeben.

## Assumptions

- Ein CMD-HD-Konfigurationsblock verwendet 512-Byte-Blöcke; ein Block entspricht 512 Byte.
- Der Kandidat für `X=0` beginnt nach LBA `X+2` und prüft die Signatur auf der dokumentierten Signaturposition im Konfigurationsblock.
- Für die Dokumentationsposition ergibt sich bei `X=0` der Byteoffset `0x5F0`, da das Dokument die Signatur bei `(X*$200+$500)+$F0` beschreibt.
- Die relative Linie wird nicht anhand des gesamten Datenträgerplatzhalters inklusive Informationsspalte berechnet, sondern ausschließlich anhand des rechten grafischen Bereichs.

## Out of Scope

- Auswertung oder Darstellung von Partitionen
- Auswertung von Volumes oder Dateisystemen
- Änderungen an DHD-Dateiinhalten
- Datenträgerverwaltung oder Partitionserstellung
- Alternative Suchstrategien oder heuristische Signaturfinder
