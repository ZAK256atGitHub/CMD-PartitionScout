# Feature Specification: CMD-HD-Partitionen in Tabellenansicht anzeigen

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-09

**Status**: Implemented

**Input**: User description: "Die bereits eingelesenen CMD-HD-Partitionen sollen oberhalb der grafischen Datenträgerdarstellung in einer Anzeige-Tabelle erscheinen. Die Tabelle zeigt ID, Name, Typ, Startposition, Größe und Systemkennzeichnung. Die originale Reihenfolge bleibt erhalten. Keine Auswahl, Sortierung, Filterung, Kontextmenüs oder Änderungen am internen Zustand."

## Abgelöst oder geändert durch

Spätere Specs haben einzelne Anforderungen dieser Spec abgelöst oder geändert. Der ursprüngliche Text unten bleibt unverändert stehen; es gilt die hier genannte neue Anforderung. Abgleich mit Code und Tests: `docs/SPEC_ABDECKUNG.md` (Stand 17.12.2026).

| Anforderung | Ursprünglich (kurz) | Abgelöst oder geändert durch | Was jetzt gilt |
|---|---|---|---|
| FR-013 | keine Auswahl, Sortierung, Kontextmenüs … | [Spec 010](../010-partitionen-grafikansicht/spec.md) FR-018 | Zeilen sind einzeln auswählbar und mit der Grafik verbunden; Sortierung, Filter, Suche, Kontextmenüs und Eigenschaftenfenster fehlen weiterhin. |
| SC-007 | keine Auswahl- oder Sortierfunktion | [Spec 010](../010-partitionen-grafikansicht/spec.md) FR-018 | Wie FR-013. |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Partitionstabelle anzeigen (Priority: P1)

Als Benutzer möchte ich nach dem Einlesen einer Partitionstabelle eine übersichtliche Tabelle oberhalb der grafischen Datenträgerdarstellung sehen, damit ich die vorhandenen Partitionen lesen kann.

**Why this priority**: Die sichtbare Partitionstabelle ist der zentrale Zweck dieses Features.

**Independent Test**: Eine DHD-Datei mit mehreren gültigen Partitionen öffnen und prüfen, ob die Tabelle oberhalb der grafischen Datenträgeransicht alle Datenzeilen in ursprünglicher Reihenfolge zeigt.

**Acceptance Scenarios**:

1. **Given** eine gültige Partitionstabelle wurde eingelesen, **When** das Hauptfenster angezeigt wird, **Then** befindet sich oberhalb der grafischen Datenträgerdarstellung eine Tabellenansicht.
2. **Given** gültige Partitionen sind vorhanden, **When** die Tabelle aktualisiert wird, **Then** wird jede Partition als eigene Tabellenzeile angezeigt.
3. **Given** die Tabelle ist sichtbar, **When** die Spalten betrachtet werden, **Then** enthält sie Partitions-ID, Name, Typ, Startposition, Größe und Systempartition.
4. **Given** mehrere Partitionen wurden eingelesen, **When** ihre Reihenfolge betrachtet wird, **Then** entspricht die Tabellenreihenfolge der ursprünglichen Reihenfolge der Partitionstabelle.

---

### User Story 2 - Systempartition eindeutig kennzeichnen (Priority: P1)

Als Benutzer möchte ich die Systempartition eindeutig in der Tabelle erkennen, damit sie nicht mit anderen Partitionen verwechselt wird.

**Why this priority**: Die Systempartition ist fachlich besonders und muss visuell eindeutig identifizierbar sein.

**Independent Test**: Eine Tabelle mit Partition 0 und weiteren Partitionen öffnen und prüfen, dass nur Partition 0 als Systempartition gekennzeichnet ist.

**Acceptance Scenarios**:

1. **Given** Partition 0 wurde eingelesen, **When** ihre Tabellenzeile angezeigt wird, **Then** ist die Systempartition-Spalte eindeutig gekennzeichnet.
2. **Given** mehrere Partitionen sind sichtbar, **When** die Systemkennzeichnung geprüft wird, **Then** ist ausschließlich Partition 0 als Systempartition markiert.
3. **Given** keine Systempartition vorhanden ist, **When** die Tabelle angezeigt wird, **Then** bleibt die Systemspalte für alle Zeilen deaktiviert oder leer.

---

### User Story 3 - Tabelle beim Öffnen und Schließen aktualisieren (Priority: P1)

Als Benutzer möchte ich, dass die Tabelle beim Öffnen einer DHD-Datei gefüllt und beim Schließen geleert wird, damit keine Daten einer vorherigen Datei bestehen bleiben.

**Why this priority**: Die Tabelle muss den aktuellen DHD-Dateizustand konsistent abbilden.

**Independent Test**: Eine Datei mit Partitionen öffnen, die Tabelle prüfen, die Datei schließen und prüfen, dass keine Zeilen bleiben.

**Acceptance Scenarios**:

1. **Given** eine DHD-Datei mit gültigen Partitionen wird erfolgreich geöffnet, **When** die interne Partitionstabelle verfügbar ist, **Then** wird die Tabellenansicht automatisch gefüllt.
2. **Given** die DHD-Datei wird geschlossen, **When** der offene Projektzustand zurückgesetzt wird, **Then** wird die Tabelle geleert.
3. **Given** eine zweite Datei wird geöffnet, **When** ihre Partitionsdaten bereitstehen, **Then** ersetzt die Tabelle die vorherigen Zeilen vollständig.
4. **Given** keine gültige Partitionstabelle vorhanden ist, **When** die Tabelle aktualisiert wird, **Then** bleibt sie leer und ohne Fehler.

---

### User Story 4 - Anzeige ohne Interaktion (Priority: P2)

Als Benutzer möchte ich eine reine Anzeigenansicht verwenden, damit ich ohne seiteneffektbehaftete Aktionen die Partitiondaten lesen kann.

**Why this priority**: Auswahl-, Bearbeitungs- und Sortierfunktionen gehören bewusst nicht zu diesem Feature.

**Independent Test**: Die Tabelle öffnen und prüfen, dass keine Auswahl, Sortierung, Filterung oder Kontextaktion angeboten wird.

**Acceptance Scenarios**:

1. **Given** die Tabelle ist sichtbar, **When** der Benutzer eine Zeile betrachtet, **Then** wird keine Auswahl- oder Hervorhebungsaktion ausgelöst.
2. **Given** die Tabelle ist sichtbar, **When** die Spaltenüberschriften betrachtet werden, **Then** bietet diese Feature-Ausgabe keine Sortieraktion an.
3. **Given** die Tabelle wird bedient, **When** keine angeforderte Aktion existiert, **Then** verändert die Bedienung weder Partitionen noch Datenträgerdarstellung.

---

### Edge Cases

- Keine Partitionstabelle oder keine gültigen Einträge: Tabelle bleibt sichtbar, aber leer.
- Ungültige Einträge werden nicht dargestellt.
- Die internen Partitionen werden beim Anzeigen nicht sortiert oder neu nummeriert.
- Identische Namen bleiben als separate Zeilen sichtbar.
- Das Schließen einer Datei leert die Tabelle vollständig.
- Fehlerhafte Daten dürfen keine UI-Ausnahme oder Beschädigung der bestehenden Datenträgeransicht verursachen.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Die Anwendung MUST oberhalb der grafischen Datenträgerdarstellung eine Tabellenansicht bereitstellen.
- **FR-002**: Nach erfolgreichem Einlesen der Partitionstabelle MUST die Tabelle alle gültigen Partitionseinträge anzeigen.
- **FR-003**: Die Tabelle MUST die Spalten „Partitions-ID“, „Name“, „Typ“, „Startposition“, „Größe“ und „Systempartition“ enthalten.
- **FR-004**: Die Tabelle MUST die Partitionsreihenfolge unverändert aus den internen Daten übernehmen.
- **FR-005**: Die Systempartition MUST eindeutig visuell gekennzeichnet werden.
- **FR-006**: Keine andere Partition als die intern als Systempartition gekennzeichnete Partition MUST als Systempartition dargestellt werden.
- **FR-007**: Beim Öffnen einer DHD-Datei MUST die Tabelle aus den aktuell verfügbaren gültigen Partitionseinträgen gefüllt werden.
- **FR-008**: Beim Schließen einer DHD-Datei MUST die Tabellenansicht vollständig geleert werden.
- **FR-009**: Änderungen an den internen gültigen Partitionsdaten MUST in der Tabelle sichtbar werden, sobald die Tabelle aktualisiert wird.
- **FR-010**: Die Tabellenansicht MUST rein zur Anzeige dienen und darf keine Partitionsdaten verändern.
- **FR-011**: Die Tabellenansicht MUST sortierbar vorbereitet sein, aber keine Sortieraktion anbieten.
- **FR-012**: Die Tabelle MUST die interne Partitions-ID als Datenbasis für spätere Auswahl- oder Navigationsfeatures bereitstellen.
- **FR-013**: Die Tabelle MUST keine Auswahl, Hervorhebung, Filterung, Suche, Sortierung, Kontextmenüs oder Eigenschaftenfenster anbieten.
- **FR-014**: Ungültige Einträge MUST nicht in der Tabelle dargestellt werden.
- **FR-015**: Keine gültige Partitionstabelle oder keine gültigen Partitionen MUST eine konsistente leere Tabellenansicht erzeugen.
- **FR-016**: Die bestehende grafische Datenträgerdarstellung und CMD-HD-Markierung MUST unverändert bleiben.

### Key Entities *(include if feature involves data)*

- **Partitionszeile**: Repräsentiert einen gültigen Partitionseintrag und referenziert seine interne Partitions-ID.
- **Partitionstabelle**: UI-Ansicht zur Anzeige geordneter Partitionseinträge.
- **Systempartition-Markierung**: Visuelles Kennzeichen für den einzigen intern als Systempartition gekennzeichneten Eintrag.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Bei einer gültigen Partitionstabelle werden in 100 % der Tests alle gültigen Partitionen in einer Tabellenansicht oberhalb der Datenträgerdarstellung angezeigt.
- **SC-002**: Die sechs geforderten Spalten werden in 100 % der Tabellenprüfungen angezeigt.
- **SC-003**: Partition 0 wird in 100 % der gültigen Tests eindeutig als Systempartition gekennzeichnet.
- **SC-004**: Keine nicht-systemische Partition wird in 100 % der Prüfungen als Systempartition markiert.
- **SC-005**: Die Tabellenreihenfolge stimmt in 100 % der Prüfungen mit der internen Einlesereihenfolge überein.
- **SC-006**: Beim Schließen einer DHD-Datei enthält die Tabelle in 100 % der Prüfungen keine Zeilen.
- **SC-007**: Keine Auswahl-, Sortier-, Filter-, Kontext- oder Bearbeitungsfunktion wird in 100 % der Feature-Prüfungen angeboten.
- **SC-008**: Bei Fehlern oder ungültigen Einträgen bleibt die Anwendung in 100 % der Prüfungen bedienbar und die bestehende Datenträgerdarstellung sichtbar.

## Assumptions

- Die Partitionseinträge liegen bereits intern in der Dokumentreihenfolge vor.
- Die Partitions-ID ist innerhalb eines geöffneten DHD-Dateizustands eindeutig und stabil.
- Systempartition bedeutet exakt die intern gekennzeichnete Partition 0.
- Die Start- und Größenwerte werden in einer für Benutzer lesbaren Einheit oder dokumentierten Darstellung angezeigt.
- Die Tabellenansicht wird oberhalb der bestehenden Datenträgeransicht platziert und verändert deren Layout nicht seitlich.

## Out of Scope

- Auswahl einzelner Partitionen
- Synchronisierung mit Datenträgergrafik oder Partitionauswahl
- Hervorhebung ausgewählter Partitionen oder Datenträger
- Bearbeitung, Kontextmenüs, Doppelklick oder Eigenschaftenfenster
- Sortierung, Filterung oder Suche
- Dateisystemanalyse oder Laufwerksbuchstaben
- Änderungen an DHD-Dateien oder Partitionsdaten
