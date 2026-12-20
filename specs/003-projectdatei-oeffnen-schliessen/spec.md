# Feature Specification: Projektdatei öffnen und schließen

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-09

**Status**: Implemented

**Input**: User description: "Der Benutzer soll über Datei > Öffnen eine Projektdatei mit der Endung .dhd auswählen, sperren und in der Titelleiste mit vollständigem Pfad anzeigen können. Datei > Schließen soll die aktuell geöffnete Datei sperren und den ursprünglichen Anwendungsnamen wiederherstellen. Immer darf nur eine Datei geöffnet sein. Kein Inhaltlesen, Speichern, Bearbeiten oder Validieren ist Teil des Features."

## Abgelöst oder geändert durch

Spätere Specs haben einzelne Anforderungen dieser Spec abgelöst oder geändert. Der ursprüngliche Text unten bleibt unverändert stehen; es gilt die hier genannte neue Anforderung. Abgleich mit Code und Tests: `docs/SPEC_ABDECKUNG.md` (Stand 17.12.2026).

| Anforderung | Ursprünglich (kurz) | Abgelöst oder geändert durch | Was jetzt gilt |
|---|---|---|---|
| FR-013 | Inhalt der Projektdatei wird nicht gelesen | [Spec 004](../004-dhd-datentraegeransicht/spec.md) FR-006; [Spec 006](../006-cmd-hd-signatur/spec.md) FR-001 | Seit Spec 004 wird die Dateigröße angezeigt, seit Spec 006 der Inhalt gelesen und ausgewertet. Die Datei wird weiter nur lesend geöffnet und nie verändert. |
| SC-007 | kein Lesen des Inhalts | [Spec 004](../004-dhd-datentraegeransicht/spec.md), [Spec 006](../006-cmd-hd-signatur/spec.md) | Wie FR-013. |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Projektdatei öffnen (Priority: P1)

Als Benutzer möchte ich über „Datei > Öffnen“ eine DHD-Projektdatei auswählen können, damit die Anwendung weiß, welche Datei ich aktuell verwende.

**Why this priority**: Das Öffnen einer Projektdatei ist der zentrale Einstieg des Features und Voraussetzung für Sperre und Titelanzeige.

**Independent Test**: Die Anwendung starten, „Datei > Öffnen“ wählen, eine `.dhd`-Datei auswählen und prüfen, ob sie gesperrt ist und ihr vollständiger Pfad in der Titelleiste erscheint.

**Acceptance Scenarios**:

1. **Given** die Anwendung läuft und keine Datei ist geöffnet, **When** der Benutzer „Datei > Öffnen“ auswählt, **Then** wird eine native Dateiauswahl geöffnet.
2. **Given** die Dateiauswahl ist geöffnet, **When** der Benutzer die angebotenen Dateitypen betrachtet, **Then** werden ausschließlich Dateien mit der Endung `.dhd` angeboten.
3. **Given** der Benutzer wählt eine `.dhd`-Datei erfolgreich aus, **When** die Auswahl bestätigt wird, **Then** wird die Datei für andere Prozesse gesperrt.
4. **Given** eine `.dhd`-Datei wurde geöffnet, **When** das Hauptfenster angezeigt wird, **Then** enthält die Titelleiste den Anwendungsnamen und den vollständigen Pfad mit Dateiname.

---

### User Story 2 - Geöffnetes Projekt schließen (Priority: P1)

Als Benutzer möchte ich eine geöffnete Projektdatei über „Datei > Schließen“ schließen können, damit ihre Sperre aufgehoben wird und keine Datei mehr als geöffnet gilt.

**Why this priority**: Das Schließen beendet den geöffneten Zustand zuverlässig und gibt die Projektdatei für andere Prozesse frei.

**Independent Test**: Eine `.dhd`-Datei öffnen, „Datei > Schließen“ auswählen und prüfen, ob die Sperre aufgehoben ist und die Titelleiste wieder nur den Anwendungsnamen enthält.

**Acceptance Scenarios**:

1. **Given** eine Projektdatei ist geöffnet, **When** der Benutzer „Datei > Schließen“ auswählt, **Then** wird die Datei als geschlossen behandelt.
2. **Given** eine Projektdatei wurde geschlossen, **When** ein anderer Prozess auf die Datei zugreift, **Then** ist die Dateisperre aufgehoben.
3. **Given** eine Projektdatei war geöffnet, **When** sie geschlossen wird, **Then** enthält die Titelleiste weder Pfad noch Dateiname und zeigt wieder nur den ursprünglichen Anwendungsnamen.
4. **Given** keine Projektdatei ist geöffnet, **When** der Benutzer „Datei > Schließen“ auswählt, **Then** entsteht keine Fehlermeldung und die Titelleiste bleibt unverändert.

---

### User Story 3 - Ausschließlich eine Projektdatei offen (Priority: P2)

Als Benutzer möchte ich sicherstellen können, dass immer höchstens eine Projektdatei geöffnet ist, damit der Anwendungszustand eindeutig bleibt.

**Why this priority**: Die feste Begrenzung auf eine Datei verhindert widersprüchliche Sperren und Titelinformationen.

**Independent Test**: Eine erste `.dhd`-Datei öffnen, danach eine zweite auswählen und prüfen, dass höchstens eine Datei gesperrt ist und die Titelleiste nur die zweite Datei zeigt.

**Acceptance Scenarios**:

1. **Given** keine Datei ist geöffnet, **When** eine `.dhd`-Datei geöffnet wird, **Then** wird genau diese Datei gesperrt.
2. **Given** eine Datei ist bereits geöffnet, **When** eine andere `.dhd`-Datei erfolgreich geöffnet wird, **Then** wird zuerst die vorherige Dateisperre aufgehoben und nur die neu ausgewählte Datei gesperrt.
3. **Given** eine neue Datei kann nicht erfolgreich ausgewählt werden, **When** die Dateiauswahl abgebrochen wird, **Then** bleibt die bestehende geöffneten Datei unverändert gesperrt.

---

### Edge Cases

- Wenn die Dateiauswahl abgebrochen wird, darf der bisherige Anwendungszustand unverändert bleiben.
- Eine bereits geöffnete Datei darf beim erneuten Öffnen derselben Datei nicht mehrfach gesperrt werden.
- Die Dateiendung `.dhd` muss bei der Dateiauswahl und Auswahl eingeschränkt werden.
- Das Schließen ohne geöffnete Datei muss keinen Fehler oder Dialog erzeugen.
- Beim Beenden der Anwendung soll der geöffneten Projektdatei keine automatische Wiederherstellungslogik zugeordnet sein.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Die Anwendung MUST „Datei > Öffnen“ mit einer Dateiauswahl verbinden.
- **FR-002**: Die Dateiauswahl MUST ausschließlich Dateien mit der Dateiendung `.dhd` anbieten oder auswählbar machen.
- **FR-003**: Nach erfolgreicher Auswahl einer `.dhd`-Datei MUST die Anwendung diese Datei für andere Prozesse sperren.
- **FR-004**: Die Dateisperre MUST bestehen bleiben, solange die ausgewählte Datei in der Anwendung geöffnet ist.
- **FR-005**: Nach erfolgreichem Öffnen MUST die Titelleiste den ursprünglichen Anwendungsnamen und den vollständigen Pfad einschließlich Dateiname anzeigen.
- **FR-006**: Die Anwendung MUST jederzeit höchstens eine Projektdatei geöffnet halten.
- **FR-007**: Wenn eine weitere `.dhd`-Datei bei bereits geöffneter Datei erfolgreich ausgewählt wird, MUST die vorherige Sperre aufgehoben und die neue Datei gesperrt werden.
- **FR-008**: Die Anwendung MUST „Datei > Schließen“ bereitstellen und die aktuell geöffnete Projektdatei schließen.
- **FR-009**: Beim Schließen MUST die Sperre der aktuell geöffneten Projektdatei aufgehoben werden.
- **FR-010**: Nach dem Schließen MUST Pfad und Dateiname aus der Titelleiste entfernt werden.
- **FR-011**: Nach dem Schließen oder beim Start ohne geöffnete Datei MUST die Titelleiste wieder nur den ursprünglichen Anwendungsnamen anzeigen.
- **FR-012**: Beim Schließen ohne geöffnete Datei MUST kein Fehler oder Zusatzdialog entstehen.
- **FR-013**: Die Anwendung MUST die Projektdatei nicht lesen, ihren Inhalt nicht verarbeiten oder validieren und keine Daten in ihr bearbeiten oder speichern.

### Key Entities *(include if feature involves data)*

- **Projektdatei**: Eine lokal ausgewählte Datei mit der Endung `.dhd`; besitzt den vollständigen Pfad und einen offenen beziehungsweise geschlossenen Zustand.
- **Offener Projektzustand**: Verweist auf höchstens eine Projektdatei und steuert deren Sperre sowie die Darstellung in der Titelleiste.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In 100 % der Startprüfungen öffnet „Datei > Öffnen“ eine Dateiauswahl, die keine anderen Dateiendungen als `.dhd` anbietet.
- **SC-002**: Nach einer erfolgreichen Auswahl ist in 100 % der Prüfungen genau die ausgewählte Datei für andere Prozesse gesperrt.
- **SC-003**: Während die Datei geöffnet ist, zeigt die Titelleiste in 100 % der Prüfungen den vollständigen Pfad einschließlich Dateiname zusammen mit dem Anwendungsnamen.
- **SC-004**: Beim Öffnen einer weiteren Datei ist in 100 % der Prüfungen höchstens eine Projektdatei gesperrt und genau die zuletzt ausgewählte Datei aktiv.
- **SC-005**: In 100 % der Schließprüfungen wird die Dateisperre aufgehoben und die Titelleiste auf den ursprünglichen Anwendungsnamen zurückgesetzt.
- **SC-006**: „Datei > Schließen“ erzeugt ohne geöffnete Datei in 100 % der Prüfungen weder Fehler noch Zusatzdialoge.
- **SC-007**: Lesen, Verarbeiten, Validieren, Speichern oder Bearbeiten des Dateiinhalts tritt in keiner der Feature-Prüfungen auf.

## Assumptions

- Der ursprüngliche Anwendungsname lautet „CMD PartitionScout“.
- Die Titelleiste soll den Anwendungsnamen und den vollständigen Pfad getrennt anzeigen, beispielsweise durch einen Bindestrich als optischen Trenner.
- Wird eine weitere Datei geöffnet, ersetzt sie die bisher geöffnete Datei; es erfolgt keine Abfrage zum Speichern von Änderungen.
- Wird die Dateiauswahl abgebrochen, bleibt der bestehende Projektzustand unverändert.
- Die Sperre ist ausschließlich ein Betriebssystemzugriffsschutz auf die ausgewählte lokale Datei und keine persistierte Anwendungseinstellung.
