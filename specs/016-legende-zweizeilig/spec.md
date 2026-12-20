# Feature Specification: Zweizeilige Legende mit Tooltips

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-12

**Status**: Implemented

**Input**: User description: "Die Legende ganz unten ist sehr breit und soll auf 2 Zeilen aufgeteilt werden. Die einzelnen Legendenpunkte sollen außerdem einen Tooltip bekommen, der genau beschreibt, was der jeweilige Bereich ist."

## Clarifications

### Session 2026-12-12

- Q: Wie werden die 13 Legendenpunkte auf die 2 Zeilen verteilt? → A: Nach Art: Zeile 1 enthält die 9 Partitionstypen (Systempartition, Native, 1541, 1571, 1581, 1581CPM, Print Queue, Foreign, Unbekannt), Zeile 2 die 4 besonderen Bereiche (Nicht zugeordnet, Nicht gespeichert, Nicht genutzt, Nicht vorhanden).
- Q: Wie ausführlich sind die Tooltips? → A: Ausführlich: Bezeichnung als erste Zeile, darunter 1–3 Sätze, was der Bereich ist (bei Partitionstypen mit Typnummer und typischer Größe, bei Bereichen mit Herkunft).
- Q: Verhalten bei schmalem Fenster? → A: Wie heute abschneiden: immer genau 2 Zeilen, was nicht passt, wird rechts abgeschnitten; die Legende verhindert nie das Verkleinern des Fensters.
- Q: Werden die entworfenen Tooltip-Texte (Tabelle in FR-005) so übernommen? → A: Ja, unverändert.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Legende in zwei Zeilen (Priority: P1)

Als Benutzer möchte ich die Legende unter den Datenträgern kompakt in zwei Zeilen sehen, damit sie bei normaler Fensterbreite vollständig sichtbar ist und das Fenster nicht unnötig breit sein muss.

**Why this priority**: Kern des Wunsches; heute ist die einzeilige Legende breiter als ein übliches Fenster und wird abgeschnitten.

**Independent Test**: Datei mit gültiger Partitionstabelle öffnen: Die Legende zeigt in Zeile 1 die 9 Partitionstypen, in Zeile 2 die 4 besonderen Bereiche, jeweils in der bisherigen Reihenfolge, Farben und Schraffuren.

**Acceptance Scenarios**:

1. **Given** eine geöffnete Datei mit gültiger Partitionstabelle, **When** die Legende angezeigt wird, **Then** besteht sie aus genau 2 Zeilen: Zeile 1 „Systempartition, Native, 1541, 1571, 1581, 1581CPM, Print Queue, Foreign, Unbekannt“, Zeile 2 „Nicht zugeordnet, Nicht gespeichert, Nicht genutzt, Nicht vorhanden“.
2. **Given** die Legende, **When** Farbfelder und Schraffuren verglichen werden, **Then** sind sie unverändert gegenüber der bisherigen Legende.
3. **Given** ein Fenster, das schmaler ist als eine Legendenzeile, **When** die Legende gezeichnet wird, **Then** bleibt sie 2 Zeilen hoch, der überstehende Teil wird rechts abgeschnitten, und das Fenster lässt sich weiterhin beliebig verkleinern.
4. **Given** eine Datei ohne gültige Partitionstabelle oder keine geöffnete Datei, **When** das Fenster angezeigt wird, **Then** ist die Legende wie bisher ausgeblendet.

---

### User Story 2 - Tooltip je Legendenpunkt (Priority: P1)

Als Benutzer möchte ich beim Verweilen mit der Maus auf einem Legendenpunkt eine genaue Beschreibung sehen, was dieser Partitionstyp bzw. Bereich bedeutet, damit ich die Darstellung ohne Handbuch verstehe.

**Why this priority**: Zweiter ausdrücklicher Wunsch; besonders die vier grauen/roten Bereiche sind ohne Erklärung leicht zu verwechseln.

**Independent Test**: Maus nacheinander auf jeden der 13 Legendenpunkte (Farbfeld oder Text) bewegen: Jeder zeigt seinen Tooltip mit Bezeichnung und Beschreibung laut Tabelle unten; zwischen den Punkten und auf leeren Flächen erscheint kein Tooltip.

**Acceptance Scenarios**:

1. **Given** die Legende, **When** die Maus auf dem Farbfeld oder der Beschriftung eines Punkts verweilt, **Then** erscheint ein Tooltip, dessen erste Zeile die Bezeichnung des Punkts ist, gefolgt von der Beschreibung laut FR-005.
2. **Given** die Legende, **When** die Maus auf einer Fläche ohne Legendenpunkt verweilt (Rand, Abstand zwischen Punkten, rechts neben der letzten Beschriftung), **Then** erscheint kein Tooltip.
3. **Given** ein Legendenpunkt, der wegen schmalen Fensters teilweise abgeschnitten ist, **When** die Maus auf seinem sichtbaren Teil verweilt, **Then** erscheint sein Tooltip.
4. **Given** die Legende, **When** sie angeklickt wird, **Then** passiert nichts (keine Auswahl, kein Fokus); sie bleibt rein informativ.

---

### Edge Cases

- Sehr schmales Fenster: Zeile 2 ist kürzer als Zeile 1 und kann noch vollständig sichtbar sein, während Zeile 1 abgeschnitten ist; jeder sichtbare Teil eines Punkts zeigt seinen Tooltip.
- Größere Systemschrift: Zeilenhöhe und Breiten richten sich nach der Schrift; die Legende bleibt 2 Zeilen hoch.
- Ein Legendenpunkt ist auch dann in der Legende und hat seinen Tooltip, wenn der Bereich in der aktuellen Datei nicht vorkommt.
- Tooltips der Blöcke im Balken (Spec 010–015) bleiben unverändert.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Die Legende MUST in genau 2 Zeilen dargestellt werden: Zeile 1 die 9 Partitionstypen, Zeile 2 die 4 besonderen Bereiche, jeweils in der bisherigen Reihenfolge, linksbündig.
- **FR-002**: Farbfelder, Schraffuren und Beschriftungen MUST unverändert bleiben; die Menge der 13 Einträge MUST gleich bleiben.
- **FR-003**: Die Legende MUST keine Mindestbreite erzwingen; ist das Fenster schmaler als eine Zeile, MUST der überstehende Teil rechts abgeschnitten werden (keine weiteren Zeilen). Ihre Höhe MUST genau 2 Zeilen entsprechen.
- **FR-004**: Jeder Legendenpunkt (Farbfeld und Beschriftung) MUST beim Verweilen der Maus einen Tooltip zeigen; außerhalb der Punkte MUST kein Tooltip erscheinen.
- **FR-005**: Die Tooltips MUST als erste Zeile die Bezeichnung und darunter folgende Beschreibung zeigen:

  | Punkt | Beschreibung |
  |-------|--------------|
  | Systempartition | Partitionstyp $FF: Partition 0 der CMD HD, immer 144 Blöcke ab Beginn des CMD-Bereichs. Enthält Konfigurationsblock, Laufwerkstabelle, HD-DOS und die Partitionstabelle; keine Benutzerdaten. |
  | Native | Partitionstyp 1: CMD-eigenes Format mit Unterverzeichnissen und frei wählbarer Größe bis knapp 16 MB. |
  | 1541 | Partitionstyp 2: Emulation eines 1541-Diskettenlaufwerks (einseitige 5,25″-Diskette, 683 Sektoren, ca. 170 KB). |
  | 1571 | Partitionstyp 3: Emulation eines 1571-Diskettenlaufwerks (doppelseitige 5,25″-Diskette, 1366 Sektoren, ca. 340 KB). |
  | 1581 | Partitionstyp 4: Emulation eines 1581-Diskettenlaufwerks (3,5″-Diskette, 3200 Sektoren, ca. 800 KB). |
  | 1581CPM | Partitionstyp 5: 1581-Emulation im CP/M-Format (für CP/M auf dem C128), ca. 800 KB. |
  | Print Queue | Partitionstyp 6: Druckerwarteschlange. Ist laut Formatbeschreibung in keinem bekannten CMD-DOS umgesetzt. |
  | Foreign | Partitionstyp 7: Für ein fremdes Betriebssystem reservierter Bereich; HD-DOS greift nicht darauf zu. |
  | Unbekannt | Partition mit einem Typwert, der keinem bekannten CMD-Partitionstyp entspricht. |
  | Nicht zugeordnet | Bereich innerhalb eines Datenträgers, der zu keiner Partition gehört (freier Platz). |
  | Nicht gespeichert | Teil eines Laufwerks laut Laufwerkstabelle hinter dem Ende seiner Datei (Datei kürzer als ihr Bereich). Bei fester Gerätegröße liest VICE hier Nullen. |
  | Nicht genutzt | Teil einer Datei hinter dem Ende ihres Bereichs laut Laufwerkstabelle; für HD-DOS nicht erreichbar. |
  | Nicht vorhanden | Bereich, der laut Partitionstabelle belegt ist, für den es aber keine Datei gibt (Datei fehlt oder Partition reicht über das Dateiende hinaus). |

- **FR-006**: Die Legende MUST weiterhin nicht auswählbar sein und keinen Tastaturfokus annehmen; Klicks darauf MUST wirkungslos sein.
- **FR-007**: Ein- und Ausblenden der Legende (nur bei gültiger Partitionstabelle) MUST unverändert bleiben.

### Key Entities *(include if feature involves data)*

- **Legendenpunkt**: Bezeichnung, Farbe, optionale Schraffur, Zeile (Partitionstyp oder besonderer Bereich) und Tooltip-Beschreibung.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Bei einer Fensterbreite von 800 Pixeln und Standardschrift sind alle 13 Legendenpunkte vollständig sichtbar (heute nicht der Fall).
- **SC-002**: Die Legende ist höchstens 65 % so breit wie die bisherige einzeilige Legende (Zeile 1 bestimmt die Breite).
- **SC-003**: Für 100 % der 13 Legendenpunkte erscheint beim Verweilen auf Farbfeld oder Beschriftung der Tooltip mit genau der Bezeichnung und Beschreibung aus FR-005; zwischen den Punkten erscheint in 100 % der Prüfungen keiner.
- **SC-004**: Ein Benutzer kann mit Hilfe der Tooltips innerhalb von 10 Sekunden erklären, worin sich „Nicht gespeichert“, „Nicht genutzt“ und „Nicht vorhanden“ unterscheiden.

## Assumptions

- Die Typbeschreibungen folgen der Formatbeschreibung in [VICE-Handbuch, Abschnitt 17.12 „The DHD disk image format“](https://vice-emu.sourceforge.io/vice_17.html#SEC440) und den Specs 010–015; Größenangaben sind Richtwerte der jeweiligen Diskettenformate.
- Die Legende bleibt wie bisher unten im Hauptfenster.
- Tooltips erscheinen mit der üblichen Verzögerung des Systems.

## Out of Scope

- Neue Legendenpunkte, andere Farben oder Schraffuren
- Klickbare Legende (z. B. Filtern nach Typ)
- Umbruch in mehr als 2 Zeilen
