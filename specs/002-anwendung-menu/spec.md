# Feature Specification: Anwendungsmenü

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-09

**Status**: Implemented

**Input**: User description: "Das Hauptfenster soll eine Menüleiste erhalten. Die Menüleiste enthält den Menüpunkt Datei mit den Einträgen Öffnen, Schließen und Beenden. Die Menüpunkte sind sichtbar und auswählbar. Sie führen noch keine Funktion aus. Das Aussehen soll den nativen Desktop-Richtlinien entsprechen. Die bestehende Funktionalität des Hauptfensters bleibt unverändert."

## Abgelöst oder geändert durch

Spätere Specs haben einzelne Anforderungen dieser Spec abgelöst oder geändert. Der ursprüngliche Text unten bleibt unverändert stehen; es gilt die hier genannte neue Anforderung. Abgleich mit Code und Tests: `docs/SPEC_ABDECKUNG.md` (Stand 17.12.2026).

| Anforderung | Ursprünglich (kurz) | Abgelöst oder geändert durch | Was jetzt gilt |
|---|---|---|---|
| FR-006 | Klick öffnet oder schließt keine Datei | [Spec 003](../003-projectdatei-oeffnen-schliessen/spec.md) FR-001, FR-008 | „Öffnen“ zeigt eine Dateiauswahl und öffnet die Datei, „Schließen“ schließt sie. |
| FR-007 | Klick führt keine Funktion aus | [Spec 003](../003-projectdatei-oeffnen-schliessen/spec.md) FR-001, FR-008; [Spec 018](../018-beenden-menue/spec.md) FR-001 | Alle drei Einträge haben ihre Funktion; „Beenden“ beendet die Anwendung. |
| SC-004 | Klick ohne Fehlermeldung und ohne Dateioperation | [Spec 003](../003-projectdatei-oeffnen-schliessen/spec.md), [Spec 018](../018-beenden-menue/spec.md) | Wie FR-006 und FR-007: Die Einträge lösen ihre Dateioperation aus. Ohne Fehlermeldung bleibt es (Spec 003 SC-006, Spec 018 SC-003). |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Datei-Menü finden und öffnen (Priority: P1)

Als Benutzer möchte ich nach dem Start eine sichtbare Menüleiste mit einem Menüpunkt „Datei“ sehen, damit ich die verfügbaren Dateiaktionen finden kann.

**Why this priority**: Die sichtbare Menüstruktur ist die zentrale Oberfläche der angefragten Funktion und bildet die Grundlage für alle weiteren Menüaktionen.

**Independent Test**: Die Anwendung starten und prüfen, ob die Menüleiste sowie der Menüpunkt „Datei“ sichtbar sind. Das Menü öffnen und die Einträge „Öffnen“, „Schließen“ und „Beenden“ prüfen.

**Acceptance Scenarios**:

1. **Given** die Anwendung wurde gestartet, **When** das Hauptfenster angezeigt wird, **Then** ist eine Menüleiste sichtbar.
2. **Given** das Hauptfenster und die Menüleiste sind sichtbar, **When** der Benutzer die Menüleiste betrachtet, **Then** enthält sie den Menüpunkt „Datei“.
3. **Given** der Menüpunkt „Datei“ ist sichtbar, **When** der Benutzer ihn auswählt, **Then** werden die Einträge „Öffnen“, „Schließen“ und „Beenden“ angezeigt.
4. **Given** die Einträge sind geöffnet, **When** der Benutzer jeden Eintrag einzeln anklickt, **Then** wird keine Fehlermeldung erzeugt.

---

### User Story 2 - Bestehende Fensterfunktionalität behalten (Priority: P2)

Als Benutzer möchte ich, dass das neue Menü die bestehende Anzeige und Bedienung des Hauptfensters nicht verändert, damit die Anwendung weiterhin wie bisher nutzbar bleibt.

**Why this priority**: Das Menü darf keine Regression der bereits gelieferten Hauptfensterfunktionalität verursachen.

**Independent Test**: Das Hauptfenster vor und nach dem Hinzufügen der Menüleiste öffnen, skalieren und schließen und dabei die vorhandene Bedienbarkeit prüfen.

**Acceptance Scenarios**:

1. **Given** das Hauptfenster wird mit sichtbarer Menüleiste gestartet, **When** der Benutzer das Fenster betrachtet und bedient, **Then** bleiben Titel, Größe, Skalierbarkeit und Schließen-Verhalten unverändert.
2. **Given** ein Menüeintrag wird angeklickt, **When** die Aktion noch keine Funktion besitzt, **Then** bleiben Fensterinhalt und Anwendungszustand unverändert.

---

### Edge Cases

- Beim Anklicken eines Menüeintrags dürfen keine Dateioperationen gestartet oder beendet werden.
- Wenn das Hauptfenster über eine geringe Bildschirmhöhe oder -breite verfügt, muss die Menüleiste weiterhin sichtbar und zugänglich sein.
- Das Menü muss in der visuellen Darstellung dem jeweils verwendeten Desktop-System folgen.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Die Anwendung MUST nach dem Start eine Menüleiste im Hauptfenster anzeigen.
- **FR-002**: Die Menüleiste MUST den sichtbaren und auswählbaren Menüpunkt „Datei“ enthalten.
- **FR-003**: Das Menü „Datei“ MUST die Einträge „Öffnen“, „Schließen“ und „Beenden“ enthalten.
- **FR-004**: Alle Menüeinträge MUST sichtbar und einzeln anklickbar sein.
- **FR-005**: Das Anklicken eines Menüeintrags MUST keine Fehlermeldung erzeugen.
- **FR-006**: Das Anklicken eines Menüeintrags MUST zum Zeitpunkt dieser Spezifikation keine Datei öffnen oder schließen.
- **FR-007**: Das Anklicken eines Menüeintrags MUST keine neue Abschluss-, Öffnen- oder Schließen-Funktion ausführen.
- **FR-008**: Die Menüleiste MUST die Ausführung, die Darstellung und die Bedienbarkeit des bestehenden Hauptfensters unverändert lassen.
- **FR-009**: Die Darstellung des Menüs MUST den nativen Desktop-Richtlinien des verwendeten Betriebssystems entsprechen.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In 100 % der manuellen Startprüfungen ist nach dem Start des Hauptfensters eine Menüleiste sichtbar.
- **SC-002**: In 100 % der Prüfungen ist der Menüpunkt „Datei“ vorhanden und kann ausgewählt werden.
- **SC-003**: Beim Öffnen von „Datei“ werden alle drei Einträge „Öffnen“, „Schließen“ und „Beenden“ angezeigt.
- **SC-004**: Jeder der drei Einträge kann angeklickt werden, ohne dass eine Fehlermeldung oder eine Dateioperation entsteht.
- **SC-005**: Nach dem Anklicken eines Eintrags bleiben das Hauptfenster und sein Inhalt unverändert sichtbar.
- **SC-006**: Die bestehende Fenstertitel-, Größenänderungs- und Schließfunktion bleibt in 100 % der Regressionprüfungen erhalten.

## Assumptions

- Die Einträge wirken als Platzhalter und erhalten in dieser Spezifikation bewusst keine Funktion.
- „Nativ“ bedeutet, dass die Oberfläche die standardmäßige Menüdarstellung des verwendeten Desktop-Betriebssystems nutzt.
- Tastaturbedienbarkeit wird nicht zusätzlich als eigene Funktion spezifiziert, bleibt aber bei einer nativen Menüleiste grundsätzlich erwartbar.
- Die vorhandene Funktionalität des Hauptfensters umfasst Titel, Anfangsgröße, freie Skalierbarkeit und vorhandenes Schließen-Verhalten.
