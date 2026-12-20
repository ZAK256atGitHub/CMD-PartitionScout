# Feature Specification: Ziehbarer Trenner zwischen oberem und unterem Bereich

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-13

**Status**: Implemented

**Input**: User description: "Der obere und der untere Bereich des Hauptfensters sollen in der Größe angepasst werden können: Man soll den Zwischenraum (Trenner) zwischen beiden Bereichen mit der Maus ziehen können."

## Clarifications

### Session 2026-12-13

- Q: Wie verträgt sich der Trenner mit der automatischen Vergrößerung beim Reiter „Analyse“ (Spec 017)? → A: Die Position wird je Reiterart gemerkt: eine Position für „Analyse“, eine gemeinsame für „Partitionen“ und „DevBlock“. Beide starten mit der heutigen Aufteilung.
- Q: Bleibt die gezogene Position nach einem Neustart erhalten? → A: Nein, nur für die laufende Sitzung. Nach dem Start gilt wieder die Standardaufteilung.
- Q: Darf ein Bereich ganz zugeklappt werden? → A: Nein. Beide Bereiche behalten eine Mindesthöhe.
- Q: Bleibt die Höhengrenze des oberen Bereichs (320 px bei „Partitionen“/„DevBlock“)? → A: Nein. Sie bestimmt nur noch die Starthöhe, der Benutzer kann den Bereich größer ziehen.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Aufteilung per Maus ändern (Priority: P1)

Als Benutzer möchte ich den Zwischenraum zwischen dem oberen Bereich (Reiter „Partitionen“, „DevBlock“, „Analyse“) und dem unteren Bereich (Datenträgeransicht mit Legende) mit der Maus nach oben oder unten ziehen, damit ich je nach Aufgabe mehr Platz für die Tabelle oder für die Grafik habe. Heute ist die Aufteilung fest: Der obere Bereich ist bei „Partitionen“ und „DevBlock“ höchstens 320 px hoch, auch wenn das Fenster viel größer ist.

**Why this priority**: Kern des Features; ohne ziehbaren Trenner gibt es keinen Mehrwert.

**Independent Test**: Anwendung starten, eine Projektdatei mit vielen Partitionen öffnen, den Trenner nach unten ziehen: Die Partitionstabelle wird höher und zeigt mehr Zeilen, die Datenträgeransicht wird entsprechend niedriger. Dann nach oben ziehen: umgekehrt.

**Acceptance Scenarios**:

1. **Given** das Hauptfenster ist geöffnet, **When** der Mauszeiger über dem Zwischenraum zwischen oberem und unterem Bereich steht, **Then** zeigt er die übliche Form für „Höhe verschieben“ an.
2. **Given** der Reiter „Partitionen“ ist aktiv, **When** der Benutzer den Trenner nach unten zieht, **Then** wird der obere Bereich größer und der untere kleiner, und zwar auch über die bisherige Grenze von 320 px hinaus.
3. **Given** der Benutzer zieht den Trenner sehr weit nach oben oder unten, **When** ein Bereich seine Mindesthöhe erreicht, **Then** lässt sich der Trenner nicht weiter ziehen; kein Bereich verschwindet ganz.
4. **Given** es ist keine Projektdatei geöffnet, **When** der Benutzer den Trenner zieht, **Then** funktioniert das genauso wie mit geöffneter Datei.

---

### User Story 2 - Getrennte Aufteilung für „Analyse“ (Priority: P2)

Als Benutzer möchte ich, dass der Reiter „Analyse“ seine eigene Aufteilung behält, damit das lange Analyse-Log viel Platz bekommt, ohne dass ich bei jedem Wechsel zurück zu „Partitionen“ oder „DevBlock“ den Trenner wieder verschieben muss.

**Why this priority**: Erhält das heutige Verhalten aus Spec 017 (Analyse bekommt mehr Höhe) und macht es zusätzlich einstellbar.

**Independent Test**: Bei „Partitionen“ den Trenner auf eine Position A ziehen, zu „Analyse“ wechseln, dort auf Position B ziehen. Zwischen den Reitern hin- und herwechseln: Bei „Partitionen“ und „DevBlock“ steht der Trenner auf A, bei „Analyse“ auf B.

**Acceptance Scenarios**:

1. **Given** die Anwendung wurde gerade gestartet, **When** der Reiter „Partitionen“ oder „DevBlock“ aktiv ist, **Then** ist die Aufteilung wie bisher (oberer Bereich bis 320 px hoch, der untere bekommt den Rest).
2. **Given** die Anwendung wurde gerade gestartet, **When** der Benutzer zum Reiter „Analyse“ wechselt, **Then** ist die Aufteilung wie bisher (oberer Bereich 3/5, unterer 2/5 der Höhe).
3. **Given** der Benutzer hat den Trenner bei „Partitionen“ verschoben, **When** er zu „DevBlock“ wechselt, **Then** steht der Trenner an derselben Stelle.
4. **Given** der Benutzer hat den Trenner bei „Analyse“ verschoben, **When** er zu „Partitionen“ wechselt und wieder zurück zu „Analyse“, **Then** steht der Trenner bei „Analyse“ wieder an der zuvor gezogenen Stelle, bei „Partitionen“ an dessen eigener Stelle.
5. **Given** der Benutzer hat Aufteilungen verschoben, **When** er eine Projektdatei schließt oder eine andere öffnet, **Then** bleiben die gezogenen Aufteilungen erhalten.
6. **Given** der Benutzer hat Aufteilungen verschoben, **When** er die Anwendung beendet und neu startet, **Then** gilt wieder die Standardaufteilung.

---

### Edge Cases

- Das Fenster wird nach dem Ziehen vergrößert oder verkleinert: Die Bereiche passen sich an, ohne dass einer unter seine Mindesthöhe fällt; das Verhältnis der gezogenen Aufteilung bleibt sinngemäß erhalten.
- Das Fenster ist so niedrig, dass beide Mindesthöhen kaum Platz haben: Die Mindesthöhen haben Vorrang; der Trenner lässt sich dann kaum oder gar nicht bewegen.
- Die Datenträgeransicht enthält viele Laufwerke: Sie wird bei kleinem unteren Bereich wie bisher scrollbar dargestellt, statt den Trenner wegzudrücken.
- Die Legende unter der Datenträgeransicht gehört zum unteren Bereich und bleibt dort sichtbar, solange sie heute sichtbar ist.
- Ein Sprung aus dem Analyse-Log auf eine Partition oder ein Laufwerk wechselt den Reiter; dabei gilt die Aufteilung des Zielreiters.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Zwischen dem oberen Bereich (Reiter) und dem unteren Bereich (Datenträgeransicht samt Legende) MUSS ein mit der Maus ziehbarer Trenner vorhanden sein.
- **FR-002**: Der Trenner MUSS sich beim Überfahren mit der Maus durch die übliche Zeigerform für vertikales Verschieben zu erkennen geben.
- **FR-003**: Beim Ziehen MÜSSEN sich die Höhen beider Bereiche fortlaufend anpassen; ihre Summe bleibt gleich.
- **FR-004**: Beide Bereiche MÜSSEN eine Mindesthöhe behalten; der obere mindestens so viel, dass die Reiterleiste und einige Zeilen sichtbar bleiben, der untere mindestens so viel wie die Datenträgeransicht heute als Mindesthöhe hat. Ganz zuklappen DARF NICHT möglich sein.
- **FR-005**: Die bisherige Höchstgrenze des oberen Bereichs (320 px bei „Partitionen“ und „DevBlock“) MUSS als feste Grenze entfallen und nur noch die Starthöhe bestimmen.
- **FR-006**: Die Anwendung MUSS zwei Aufteilungen getrennt führen: eine für den Reiter „Analyse“ und eine gemeinsame für „Partitionen“ und „DevBlock“. Beim Reiterwechsel MUSS die Aufteilung des neuen Reiters gelten.
- **FR-007**: Die Startwerte MÜSSEN der heutigen Aufteilung entsprechen: bei „Partitionen“/„DevBlock“ oberer Bereich bis 320 px, bei „Analyse“ Verhältnis 3 : 2 (oben : unten).
- **FR-008**: Gezogene Aufteilungen MÜSSEN bis zum Beenden der Anwendung erhalten bleiben, auch über Schließen und Öffnen von Projektdateien hinweg. Sie WERDEN NICHT über einen Neustart hinweg gespeichert.
- **FR-009**: Alle übrigen Funktionen der Ansichten (Auswahl, Tooltips, Scrollen, Sprünge aus dem Analyse-Log, Escape zum Aufheben der Auswahl) MÜSSEN unverändert funktionieren.
- **FR-010**: Das Analyse-Log ist von diesem Feature nicht betroffen: Es ändert sich nur die Darstellung des Fensters, nicht die Auswertung der Datei; es gibt keine neuen Log-Einträge oder Glossarbegriffe.

### Key Entities

- **Aufteilung**: Die Höhen von oberem und unterem Bereich für eine Reitergruppe. Es gibt genau zwei: „Analyse“ und „Partitionen/DevBlock“. Lebt nur für die laufende Sitzung.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Ein Benutzer kann die Aufteilung mit einer einzigen Ziehbewegung ändern, ohne Menü oder Dialog.
- **SC-002**: Bei einem 1000 × 700 großen Fenster lässt sich der obere Bereich bei „Partitionen“ deutlich über 320 px hinaus vergrößern (mindestens bis etwa zur Hälfte der Fensterhöhe und darüber).
- **SC-003**: Nach beliebig vielen Reiterwechseln steht der Trenner bei jeder Reitergruppe zu 100 % an der zuletzt dort gezogenen Stelle (bei unveränderter Fenstergröße).
- **SC-004**: Unmittelbar nach dem Start ist die Aufteilung für beide Reitergruppen nicht von der heutigen zu unterscheiden.
- **SC-005**: Kein Bereich lässt sich so klein ziehen, dass die Reiterleiste oder die Datenträgeransicht nicht mehr erkennbar ist.

## Assumptions

- „Oberer Bereich“ sind die drei Reiter, „unterer Bereich“ die Datenträgeransicht zusammen mit der Legende; die Legende wird nicht separat verschiebbar.
- Bei Änderung der Fenstergröße verteilt sich die Größenänderung nach dem üblichen Verhalten: Bei „Partitionen“/„DevBlock“ wächst vor allem der untere Bereich mit, bei „Analyse“ bleibt das Verhältnis etwa erhalten. Genaue Regeln legt der Plan fest.
- Doppelklick auf den Trenner zum Zurücksetzen und ein Menüeintrag „Aufteilung zurücksetzen“ gehören nicht zum Umfang.
- Tastatursteuerung des Trenners ist nicht Teil dieses Features (Tastenkürzel folgen in einem eigenen Feature).
- Es wird keine Einstellungsdatei angelegt.
