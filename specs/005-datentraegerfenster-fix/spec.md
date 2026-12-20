# Feature Specification: Datenträgerdarstellung begrenzt Fenstergröße

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-09

**Status**: Implemented

**Input**: User description: "Nach wiederholtem Öffnen und Schließen von DHD-Dateien vergrößert sich das Hauptfenster automatisch in der Breite. Die Datenträgerdarstellung muss vollständig in den verfügbaren Anzeigebereich passen und darf das Fenster nicht vergrößern, verkleinern oder bei wiederholten Vorgängen ändern. Die proportionale Größenberechnung bleibt erhalten."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Fenstergröße beim Öffnen unverändert halten (Priority: P1)

Als Benutzer möchte ich eine DHD-Datei öffnen können, ohne dass das Hauptfenster seine Größe automatisch verändert, damit mein Arbeitsbereich stabil bleibt.

**Why this priority**: Das unerwünschte Breitenwachstum tritt direkt beim Öffnen auf und verhindert eine vorhersehbare Fensterbedienung.

**Independent Test**: Die Fenstergröße erfassen, eine DHD-Datei öffnen und Breite sowie Höhe danach unverändert prüfen.

**Acceptance Scenarios**:

1. **Given** das Hauptfenster hat eine bekannte Größe, **When** eine DHD-Datei erfolgreich geöffnet wird, **Then** bleibt die Fenstergröße exakt unverändert.
2. **Given** die Datei ist sehr groß, **When** der Datenträger dargestellt wird, **Then** bleibt der Platzhalter vollständig innerhalb des verfügbaren Darstellungsbereichs.
3. **Given** die Datei ist sehr klein, **When** der Datenträger dargestellt wird, **Then** erzwingt die Darstellung keine Fenster- oder Layoutvergrößerung.

---

### User Story 2 - Fenstergröße beim Schließen unverändert halten (Priority: P1)

Als Benutzer möchte ich eine DHD-Datei schließen können, ohne dass das Hauptfenster seine Größe verändert oder sich neu ausrichtet, damit der bestehende Arbeitsbereich erhalten bleibt.

**Why this priority**: Das Schließen darf nicht zu einem zusätzlichen Wachstum oder einer anderen Fensteranpassung führen.

**Independent Test**: Eine DHD-Datei öffnen, Fenstergröße erfassen, die Datei schließen und Größe sowie sichtbare Darstellungsgrenzen erneut prüfen.

**Acceptance Scenarios**:

1. **Given** eine DHD-Datei und die Datenträgerdarstellung sind sichtbar, **When** die Datei geschlossen wird, **Then** bleibt die Fenstergröße unverändert.
2. **Given** die Datenträgerdarstellung wird entfernt, **When** der freie Bereich neu berechnet wird, **Then** entsteht kein horizontaler Layoutfehler.
3. **Given** kein Datenträger ist mehr sichtbar, **When** das Hauptfenster weiter bedient wird, **Then** bleibt seine Größe unverändert.

---

### User Story 3 - Mehrfaches Öffnen und Schließen stabil halten (Priority: P1)

Als Benutzer möchte ich DHD-Dateien wiederholt öffnen und schließen können, ohne dass das Hauptfenster mit jedem Vorgang breiter wird.

**Why this priority**: Wiederholte Vorgänge müssen ein stabiler Regressionsfall bleiben und dürfen keine kumulative Größenänderung erzeugen.

**Independent Test**: Die Ausgangsgröße erfassen und mindestens mehrfach dieselbe Datei öffnen und schließen; nach jedem Vorgang Breite und Höhe prüfen.

**Acceptance Scenarios**:

1. **Given** das Hauptfenster hat seine Ausgangsgröße, **When** eine Datei mehrfach geöffnet und geschlossen wird, **Then** bleibt die Fenstergröße bei jedem Vorgang gleich.
2. **Given** eine sehr große Datei wird geöffnet, **When** die Datenträgerdarstellung neu berechnet wird, **Then** überschreitet sie nicht die verfügbare Breite.
3. **Given** eine sehr kleine Datei wird geöffnet, **When** die Darstellung neu berechnet wird, **Then** bleibt sie sichtbar, ohne das Fenster zu vergrößern.

---

### User Story 4 - Fenstergrößenänderung korrekt folgen (Priority: P2)

Als Benutzer möchte ich das Hauptfenster manuell vergrößern und verkleinern können, ohne dass die Datenträgerdarstellung außerhalb des sichtbaren Bereichs liegt.

**Why this priority**: Die Darstellung muss innerhalb jeder vom Benutzer gewählten Fenstervariante korrekt skalieren.

**Independent Test**: Einen Datenträger anzeigen, das Fenster auf mindestens zwei Breiten ändern und prüfen, dass der Platzhalter vollständig sichtbar bleibt und seine proportionale Breite erhalten bleibt.

**Acceptance Scenarios**:

1. **Given** ein Datenträger ist sichtbar, **When** das Fenster vergrößert wird, **Then** wird der Platzhalter innerhalb des neuen Anzeigebereichs neu berechnet.
2. **Given** ein Datenträger ist sichtbar, **When** das Fenster verkleinert wird, **Then** bleibt die Darstellung vollständig sichtbar und erzeugt keinen horizontalen Überlauf.
3. **Given** das Fenster wurde manuell skaliert, **When** die proportionale Größe geprüft wird, **Then** bleibt die relative Größenlogik erhalten.

---

### Edge Cases

- Ein Platzhalter darf keine Mindestbreite erzwingen, die größer als die verfügbare Grafikfläche ist.
- Sehr große Dateien dürfen die Datenträgerdarstellung nicht außerhalb des Hauptfensterinhaltspositionieren.
- Sehr kleine Dateien dürfen nicht zu einer negativen oder unzulässig großen Platzhalterbreite führen.
- Mehrere wiederholte Öffnen-/Schließen-Zyklen dürfen die vom Benutzer gewählte Fenstergröße nicht kumulieren.
- Bei manueller Fensterverkleinerung darf keine horizontale Leiste oder kein Layoutüberlauf entstehen.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Das Öffnen einer DHD-Datei MUST die Breite und Höhe des Hauptfensters unverändert lassen.
- **FR-002**: Das Schließen einer DHD-Datei MUST die Breite und Höhe des Hauptfensters unverändert lassen.
- **FR-003**: Die Datenträgerdarstellung MUST ihre Breite und Höhe am verfügbaren Anzeigebereich des Hauptfensters ausrichten.
- **FR-004**: Die Datenträgerdarstellung MUST keine automatische Änderung der Hauptfenstergröße auslösen.
- **FR-005**: Die Platzhalterbreite MUST ausschließlich durch den verfügbaren Platz begrenzt werden und darf ihn nicht überschreiten.
- **FR-006**: Eine Mindestbreite MUST auf die verfügbare Darstellungsbreite begrenzt werden und darf diese nicht erzwingen.
- **FR-007**: Die proportionale Größenberechnung MUST beim Öffnen, Schließen und Fenster-Resize erhalten bleiben.
- **FR-008**: Mehrfaches Öffnen und Schließen MUST die Fenstergröße nicht kumulativ verändern.
- **FR-009**: Eine manuelle Größenänderung des Hauptfensters MUST die Datenträgerdarstellung innerhalb des neuen Anzeigebereichs neu berechnen.
- **FR-010**: Die Datenträgerdarstellung MUST bei jeder Fensterbreite vollständig sichtbar bleiben und keinen horizontalen Layoutüberlauf erzeugen.
- **FR-011**: Das Feature MUST keine Änderungen am Datenträgerdesign, an der Datenträgerlogik oder am Öffnen/Schließen der DHD-Datei vornehmen.

### Key Entities *(include if feature involves data)*

- **Darstellungsfläche**: Der verfügbare zentrale Bereich des Hauptfensters, dessen Maße die Platzhaltergrenzen bestimmen.
- **Datenträgerplatzhalter**: Der grafische Bereich eines Datenträgers, dessen berechnete Breite den verfügbaren Bereich niemals überschreiten darf.
- **Fenstergröße**: Breite und Höhe des Hauptfensters, die durch Öffnen oder Schließen einer Datei unverändert bleiben.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In 100 % der Öffnungsprüfungen bleibt die vorher erfasste Fenstergröße unverändert.
- **SC-002**: In 100 % der Schließprüfungen bleibt die vorher erfasste Fenstergröße unverändert.
- **SC-003**: Nach mindestens 10 wiederholten Öffnen-/Schließen-Zyklen unterscheidet sich die Fenstergröße nicht von der Ausgangsgröße.
- **SC-004**: Der Platzhalterbereich überschreitet in 100 % der Größenprüfungen nicht die verfügbare Darstellungsbreite.
- **SC-005**: Bei sehr kleinen und sehr großen Dateien bleibt die Datenträgerdarstellung in 100 % der Prüfungen sichtbar und vollständig innerhalb des Fensters.
- **SC-006**: Bei mindestens zwei manuellen Fensterbreiten entsteht kein horizontaler Layoutüberlauf.
- **SC-007**: Die relative proportionale Platzhalterbreite bleibt in 100 % der Proportionstests unverändert korrekt.

## Assumptions

- Die vorhandene Anfangsgröße des Hauptfensters wird als benutzergewählte Ausgangsgröße behandelt.
- Die Datenträgerdarstellung darf die Fenstergröße weder als Größevorgabe noch als implizites Größenminimum beeinflussen.
- Die proportionale Skalierungslogik bleibt unverändert und wird nur räumlich begrenzt.
- Horizontale Layoutfehler werden als sichtbarer Überlauf des Platzhalters außerhalb der zentralen Anzeigefläche verstanden.

## Out of Scope

- Änderung des Datenträgerdesigns
- Änderung der Datenträgerlogik
- Zusätzliche Datenträgertypen
- Änderungen am Öffnen oder Schließen von DHD-Dateien
- Änderungen an der bestehenden proportionalen Skalierungslogik
