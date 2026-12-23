# Feature Specification: Dunkler Grafikbereich

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-23

**Status**: Implemented (23.12.2026) – Handtest unter Linux bestanden, unter Windows 11 offen

**Input**: User description: "Dunkler Grafikbereich (Spec 041): Der Grafikbereich der Anwendung soll im dunklen Modus ebenfalls dunkel dargestellt werden. Vorgaben aus docs/OFFENE_PUNKTE.md und Spec 040 berücksichtigen."

Vorgabe aus `docs/OFFENE_PUNKTE.md` (entschieden am 22.12.2026): Im Dunkelmodus des Systems bleibt der untere Bereich weiß, auch leer nach dem Start (Spec 020, FR-017). Hintergrund, Infofeld, Balken, Schraffuren und Legende brauchen dunkle Farben, auch beim Wechsel im laufenden Betrieb.

## Clarifications

### Session 2026-12-23

- Q: Welche Farben haben die Typleisten der Partitionen im dunklen Grafikbereich? → A: Unverändert dieselben Pastellfarben wie im hellen Modus.
- Q: Welche Leistenfarbe hat „Nicht zugeordnet“ im dunklen Grafikbereich? → A: Fast Weiß, als Umkehrung des heutigen Schwarz; „Nicht gespeichert“ und „Nicht genutzt“ werden mittelgrau.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Grafikbereich passt zum dunklen System (Priority: P1)

Als Anwender mit dunklem Systemdesign möchte ich, dass auch der untere Bereich mit den Datenträgern dunkel ist, damit mich keine große weiße Fläche blendet und das Fenster einheitlich aussieht.

**Why this priority**: Das ist der eigentliche Nutzen; die weiße Fläche fällt schon beim Start ohne geöffnete Datei auf.

**Independent Test**: Die Anwendung bei dunklem Systemdesign starten, den leeren Bereich ansehen und dann `drive56.dhd` öffnen.

**Acceptance Scenarios**:

1. **Given** ein dunkles Systemdesign, **When** die Anwendung ohne Datei startet, **Then** ist der leere Grafikbereich dunkel.
2. **Given** ein dunkles Systemdesign, **When** ein Abbild geöffnet ist, **Then** sind Zeilenhintergrund, Infofeld und Blockkörper dunkel, die Schrift ist hell, und Infofeld und Trennlinien heben sich vom Hintergrund ab.
3. **Given** ein dunkles Systemdesign, **When** Partitionen verschiedener Typen sichtbar sind, **Then** haben ihre Leisten dieselben Farben wie im hellen Modus.
4. **Given** ein Datenträger ohne lesbare Partitionstabelle, **When** er im dunklen Modus angezeigt wird, **Then** ist auch sein leerer Balken dunkel und als Fläche erkennbar.
5. **Given** ein helles Systemdesign, **When** dieselbe Datei geöffnet ist, **Then** sieht der Grafikbereich aus wie vor diesem Feature.

---

### User Story 2 - Alle Kennzeichnungen bleiben im Dunkeln erkennbar (Priority: P1)

Als Anwender mit dunklem Systemdesign möchte ich Sonderbereiche, Warnungen, Marker und Auswahl genauso sicher unterscheiden wie im hellen Modus.

**Why this priority**: Die Farben tragen Bedeutung. Ein dunkler Bereich, in dem Schraffuren oder Warnungen verschwinden, wäre schlechter als der heutige weiße.

**Independent Test**: Im dunklen Modus Testabbilder öffnen, die zusammen alle vier Sonderbereiche, eine abgeschnittene Partition, Hinweise im Infofeld und den CMD-HD-Marker zeigen, und jede Kennzeichnung mit der Legende vergleichen.

**Acceptance Scenarios**:

1. **Given** der dunkle Modus, **When** „Nicht zugeordnet“ sichtbar ist, **Then** hat der Bereich eine fast weiße Leiste und seine gewohnte Schraffur auf dunklem Körper.
2. **Given** der dunkle Modus, **When** „Nicht gespeichert“, „Nicht genutzt“ oder „Nicht vorhanden“ sichtbar sind, **Then** haben die ersten beiden eine mittelgraue und der letzte eine rote Leiste, und die Schraffuren unterscheiden sich in Richtung bzw. Farbe wie bisher.
3. **Given** eine Partition, die teilweise nicht gespeichert, nicht genutzt oder nicht vorhanden ist, **When** sie im dunklen Modus gezeichnet wird, **Then** ist der betroffene Teil im Körper sichtbar schraffiert.
4. **Given** der dunkle Modus, **When** ein Block gewählt, ein Datenträger markiert oder der frühere Bereich einer gelöschten Partition umrandet ist, **Then** ist die Kennzeichnung klar zu sehen.
5. **Given** der dunkle Modus, **When** ein Datenträger Warnungen oder neutrale Hinweise hat, **Then** sind beide lesbar und farblich verschieden.
6. **Given** der dunkle Modus, **When** der Anwender die Legende ansieht, **Then** zeigen ihre Kästchen dieselben Farben und Schraffuren wie die Blöcke, und ihre Texte sind lesbar.

---

### User Story 3 - Wechsel im laufenden Betrieb (Priority: P2)

Als Anwender, dessen System abends automatisch auf dunkel wechselt, möchte ich, dass der Grafikbereich ohne Neustart mitwechselt und ich an derselben Stelle weiterarbeiten kann.

**Why this priority**: Ohne den Wechsel wäre das Fenster bis zum Neustart halb hell und halb dunkel; der Hauptnutzen besteht aber schon mit US1 und US2.

**Independent Test**: Ein Abbild öffnen, einen Block wählen, scrollen und das Systemdesign in beide Richtungen umstellen.

**Acceptance Scenarios**:

1. **Given** ein geöffnetes Abbild, **When** das System von hell auf dunkel oder zurück wechselt, **Then** wechselt der ganze Grafikbereich samt Legende ohne Neustart und ohne erneutes Öffnen der Datei.
2. **Given** ein gewählter Block, ein markierter Datenträger oder eine Umrandung, **When** das Design wechselt, **Then** bleiben sie ebenso erhalten wie die Scrollposition und die Aufteilung des Fensters.
3. **Given** keine geöffnete Datei, **When** das Design wechselt, **Then** wechselt auch der leere Bereich.

---

### Edge Cases

- Mehrfacher Wechsel hin und her: Nach der Rückkehr zu hell sind keine dunklen Farben übrig, und umgekehrt.
- Eigenes Farbschema des Desktops statt eines ausdrücklichen Hell-/Dunkelmodus: Maßgeblich ist, ob die übrigen Listen und Tabellen der Anwendung hell oder dunkel sind, damit nie beides gemischt erscheint.
- Hervorhebungsfarbe des Systems liegt nahe am dunklen Hintergrund: Auswahl und Markierung bleiben durch Punktraster bzw. Rahmen erkennbar; die Farbe selbst bestimmt weiterhin das System.
- Sehr schmale Blöcke (6 px): Leiste, Rand und Fuge bleiben auch im Dunkeln unterscheidbar.
- Öffnen, Schließen oder Ersetzen einer Datei nach einem Wechsel: Die neuen Zeilen erscheinen im aktuellen Design.
- Ein Tooltip ist beim Wechsel offen: Er darf in den alten Farben stehen bleiben, der nächste erscheint im neuen Design.

## Requirements *(mandatory)*

### Functional Requirements

**Darstellung**

- **FR-001**: Der Grafikbereich MUST bei dunklem Systemdesign dunkel und bei hellem Systemdesign hell erscheinen, auch ohne geöffnete Datei. Das ersetzt FR-017 aus Spec 020.
- **FR-002**: Die Entscheidung hell oder dunkel MUST für Grafikbereich, Legende und die übrigen Listen und Tabellen der Anwendung immer gleich ausfallen.
- **FR-003**: Im dunklen Modus MUST Zeilenhintergrund, Infofeld, Blockkörper und leerer Balken dunkel und die Schrift hell sein. Infofeld, Trennlinien, Blockränder und Fugen MUST erkennbar bleiben.
- **FR-004**: Die Leistenfarben der Partitionstypen MUST in beiden Modi gleich sein (Spec 020, FR-006).
- **FR-005**: Im dunklen Modus MUST die Leiste fast weiß für „Nicht zugeordnet“, mittelgrau für „Nicht gespeichert“ und „Nicht genutzt“ und rot für „Nicht vorhanden“ sein. Art und Richtung der Schraffuren MUST wie im hellen Modus sein, auch bei teilweise betroffenen Partitionen.
- **FR-006**: Warnkennzeichnung abgeschnittener Partitionen, CMD-HD-Marker, Umrandung gelöschter Partitionen (Spec 029), Laufwerkssymbol sowie Warnungen und neutrale Hinweise im Infofeld MUST im dunklen Modus erkennbar sein und ihre Bedeutung (z. B. Rot für Warnung) behalten.
- **FR-007**: Auswahl und Markierung MUST in beiden Modi die Hervorhebungsfarbe des Systems verwenden.
- **FR-008**: Die Legende MUST in beiden Modi dieselben Farben und Schraffuren zeigen wie die Blöcke.
- **FR-009**: Tooltips MUST in beiden Modi die Tooltip-Farben des Systems behalten (Spec 011).

**Lesbarkeit im dunklen Modus**

- **FR-010**: Schrift MUST gegenüber der Fläche, auf der sie steht, ein Kontrastverhältnis von mindestens 4,5:1 haben, gegenüber Schraffurlinien mindestens 3:1.
- **FR-011**: Leisten, Warnrand, CMD-HD-Marker und Umrandung gelöschter Partitionen MUST gegenüber dem dunklen Blockkörper mindestens 3:1 haben, Schraffurlinien gegenüber ihrer Füllung mindestens 2:1.

**Wechsel im laufenden Betrieb**

- **FR-012**: Ein Wechsel des Systemdesigns MUST den ganzen Grafikbereich samt Legende sofort umstellen, in beide Richtungen und beliebig oft, ohne Neustart.
- **FR-013**: Der Wechsel MUST Datei, Auswahl, Markierung, Umrandung, Scrollposition und Aufteilung des Fensters unverändert lassen und MUST NOT die Datei neu auswerten.

**Unverändert**

- **FR-014**: Im hellen Modus MUST der Grafikbereich genauso aussehen wie vor diesem Feature.
- **FR-015**: Aufbau, Maße, Beschriftungen, Tooltip-Texte und Bedienung des Grafikbereichs MUST in beiden Modi gleich und unverändert bleiben.
- **FR-016**: Das Analyse-Log ist nicht betroffen: Es ändert sich nur die Darstellung, nicht die Auswertung. Es gibt keine neuen Log-Einträge und Glossarbegriffe, und die Vergleichsdateien des Logs MUST unverändert bleiben.

**Tests und Dokumentation**

- **FR-017**: Automatische Tests MUST beide Modi, die Kontraste aus FR-010 und FR-011, den Wechsel in beide Richtungen und das unveränderte helle Aussehen absichern. Der bisherige Test, der den Bereich bei dunklem System hell verlangt, MUST ersetzt werden; der Schutz vor heller Schrift auf hellem Infofeld (Spec 040) MUST erhalten bleiben.
- **FR-018**: `docs/SPEC_ABDECKUNG.md` und `docs/OFFENE_PUNKTE.md` MUST nachgezogen werden; in Spec 020 MUST ein Hinweis auf die Ablösung von FR-017 stehen.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Bei dunklem Systemdesign bleibt im Grafikbereich keine helle Hintergrundfläche, weder leer noch mit geöffneter Datei.
- **SC-002**: 100 % der Texte und Kennzeichnungen im dunklen Grafikbereich erreichen die Kontraste aus FR-010 und FR-011.
- **SC-003**: Im hellen Modus ist die Darstellung derselben Datei vor und nach dem Feature bildgleich. Ausnahme seit dem Handtest am 23.12.2026: Die Kreuzschraffur „Nicht genutzt“ ist dunkler, damit sie besser zu erkennen ist.
- **SC-004**: Ein Wechsel des Systemdesigns ist innerhalb einer Sekunde vollständig sichtbar; Auswahl, Markierung und Scrollposition bleiben in allen Fällen erhalten.
- **SC-005**: Im Handtest unter Linux und Windows 11 lassen sich im dunklen Modus alle Einträge der Legende den Blöcken eindeutig zuordnen.

## Assumptions

- Die Anwendung folgt nur dem System; einen eigenen Umschalter hell/dunkel gibt es nicht.
- Die übrigen Bereiche (Reiter, Tabellen, Menüs) folgen dem System bereits und wurden mit Spec 040 für den Dunkelmodus korrigiert.
- Die genauen dunklen Farbwerte legt der Plan fest; der Entwickler beurteilt sie im Handtest.
- Ob ein Wechsel im laufenden Betrieb ankommt, hängt davon ab, dass das System ihn der Anwendung meldet. Meldet ein Linux-Desktop ihn nicht, wechselt auch der Rest der Anwendung erst beim nächsten Start.

## Out of Scope

- Eigener Umschalter oder frei wählbare Farben
- Änderung der Typfarben oder des hellen Aussehens
- Dunkle Farben außerhalb des Grafikbereichs und seiner Legende
- Neue Bildschirmfotos oder Banner für die README
