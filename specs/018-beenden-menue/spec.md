# Feature Specification: Menüeintrag „Beenden“ beendet die Anwendung

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-13

**Status**: Implemented

**Input**: User description: "Der Beenden-Menüeintrag soll die Anwendung auch beenden."

## Clarifications

### Session 2026-12-13

- Q: Soll „Datei → Beenden“ vor dem Beenden nachfragen? → A: Nein, ohne Rückfrage. Die Anwendung ändert keine Dateien, es gibt nie ungespeicherte Änderungen.
- Q: Bekommt „Beenden“ ein Tastenkürzel? → A: Vorerst nicht. Tastenkürzel kommen in einem späteren Feature, das die je Zielsystem unterschiedlichen Kürzel berücksichtigen muss.
- Q: Wird „Beenden“ optisch von den Datei-Einträgen abgesetzt? → A: Ja, durch eine Trennlinie direkt oberhalb von „Beenden“ (Nachtrag nach der Umsetzung).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Anwendung über das Menü beenden (Priority: P1)

Als Benutzer möchte ich die Anwendung über „Datei → Beenden“ schließen können, damit der seit Spec 002 vorhandene Menüeintrag das tut, was er verspricht. Heute ist der Eintrag zwar sichtbar und auswählbar, bewirkt aber nichts.

**Why this priority**: Einziger Inhalt dieses Features; ein wirkungsloser Menüeintrag verwirrt den Benutzer.

**Independent Test**: Anwendung starten, „Datei → Beenden“ wählen: Das Hauptfenster schließt sich und die Anwendung endet ohne Fehlermeldung. Dasselbe mit einer geöffneten Projektdatei wiederholen und danach prüfen, dass die Datei nicht mehr gesperrt ist.

**Acceptance Scenarios**:

1. **Given** die Anwendung läuft ohne geöffnete Projektdatei, **When** der Benutzer „Datei → Beenden“ wählt, **Then** schließt sich das Hauptfenster sofort, ohne Rückfrage, und die Anwendung endet regulär (ohne Fehlerstatus).
2. **Given** eine geöffnete Projektdatei, **When** der Benutzer „Datei → Beenden“ wählt, **Then** endet die Anwendung ohne Rückfrage, und die Sperre der Projektdatei (und ihrer LUN-Dateien) ist freigegeben, sodass eine andere Instanz sie sofort öffnen kann.
3. **Given** die Anwendung läuft, **When** der Benutzer das Hauptfenster über das Schließen-Symbol der Titelleiste schließt, **Then** verhält sich die Anwendung genau wie bisher, also genauso wie bei „Beenden“.

---

### Edge Cases

- Ein früherer Öffnungsversuch ist fehlgeschlagen und es ist keine Datei geöffnet: „Beenden“ beendet trotzdem regulär.
- „Beenden“ wird gewählt, während kein Dialog offen ist; andere Fenster der Anwendung gibt es nicht.
- Die Einträge „Öffnen“ und „Schließen“ sowie Reihenfolge und Beschriftung der Einträge des Menüs „Datei“ bleiben unverändert; neu ist nur die Trennlinie vor „Beenden“.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Die Auswahl von „Datei → Beenden“ MUST die Anwendung beenden.
- **FR-002**: Das Beenden über „Beenden“ MUST denselben Ablauf nehmen wie das Schließen des Hauptfensters über die Titelleiste; insbesondere MUST eine geöffnete Projektdatei dabei freigegeben werden.
- **FR-003**: Vor dem Beenden MUST keine Rückfrage erscheinen.
- **FR-004**: Die Anwendung MUST beim Beenden über „Beenden“ regulär enden (Erfolgsstatus, keine Fehlermeldung).
- **FR-005**: „Beenden“ MUST vorerst kein Tastenkürzel erhalten; Beschriftung des Eintrags MUST unverändert bleiben, und „Beenden“ MUST der letzte Eintrag des Menüs „Datei“ bleiben.
- **FR-006**: Das Analyse-Log (Spec 017) MUST unverändert bleiben: Das Beenden ist kein Schritt der Auswertung einer Datei und erzeugt keinen Log-Eintrag.
- **FR-007**: Direkt oberhalb von „Beenden“ MUST eine Trennlinie stehen, die „Beenden“ von „Öffnen“ und „Schließen“ absetzt.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In 100 % der Fälle ist die Anwendung nach Auswahl von „Datei → Beenden“ innerhalb von 1 Sekunde beendet, mit und ohne geöffnete Projektdatei.
- **SC-002**: Unmittelbar nach dem Beenden mit geöffneter Projektdatei lässt sich dieselbe Datei in einer neuen Instanz ohne Sperr-Fehlermeldung öffnen.
- **SC-003**: Beim Beenden erscheint in 0 % der Fälle ein Dialog.

## Assumptions

- Das Freigeben der Projektdatei beim Schließen des Fensters (Spec 003) funktioniert bereits und wird wiederverwendet.
- Die Anwendung hat nur ein Hauptfenster; mit seinem Schließen endet die Anwendung.

## Out of Scope

- Tastenkürzel für Menüeinträge (eigenes, späteres Feature mit je Zielsystem unterschiedlichen Kürzeln)
- Rückfrage- oder Bestätigungsdialoge
- Wiederherstellen der zuletzt geöffneten Datei beim nächsten Start
