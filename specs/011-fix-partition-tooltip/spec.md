# Feature Specification: Lesbare Tooltips der Partitionsblöcke

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-11

**Status**: Implemented

**Input**: User description: "Fix: Die Tooltips für die Partitionen in der grafischen Datenträger-Ansicht (Grafikausgabe) werden komplett schwarz dargestellt, sodass man den Text darin nicht lesen kann. Die Tooltips müssen lesbar sein (ausreichender Kontrast zwischen Text und Hintergrund)."

## Ausgangslage

Spec 010 hat in der grafischen Datenträger-Ansicht Partitionsblöcke eingeführt. Fährt der Benutzer mit der Maus über einen Block, erscheint ein Tooltip mit Name, Typ, Start und Größe der Partition (bzw. des freien Bereichs).

Der Tooltip erscheint zwar an der richtigen Stelle und in der richtigen Größe, seine Fläche ist aber vollständig schwarz. Der Text darin ist nicht lesbar. Andere Tooltips der Anwendung sind nicht betroffen.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Partitionsdetails im Tooltip lesen (Priority: P1)

Als Benutzer möchte ich beim Überfahren eines Partitionsblocks in der grafischen Ansicht einen gut lesbaren Tooltip sehen. So erfahre ich die Details einer Partition, ohne in die Partitionstabelle wechseln zu müssen.

**Why this priority**: Ohne lesbaren Tooltip ist die Funktion aus Spec 010 für den Benutzer wertlos. Das ist der gesamte Fehler.

**Independent Test**: `test_data/drive56.dhd` öffnen, mit der Maus über einen Partitionsblock und über einen freien Bereich fahren und prüfen, dass der Tooltip-Text lesbar ist.

**Acceptance Scenarios**:

1. **Given** eine DHD-Datei mit Partitionen ist geöffnet, **When** der Benutzer mit der Maus über einem Partitionsblock verweilt, **Then** erscheint ein Tooltip, dessen Hintergrund nicht schwarz ist und dessen Text sich deutlich vom Hintergrund abhebt.
2. **Given** eine DHD-Datei mit freiem (nicht belegtem) Bereich ist geöffnet, **When** der Benutzer über dem freien Bereich verweilt, **Then** gilt dasselbe wie in Szenario 1.
3. **Given** eine Partition reicht über das Dateiende hinaus, **When** der Benutzer über ihrem Block verweilt, **Then** ist auch der Warnhinweis im Tooltip lesbar.
4. **Given** ein Tooltip eines Partitionsblocks wird angezeigt, **When** er mit anderen Tooltips der Anwendung verglichen wird, **Then** hat er dasselbe Erscheinungsbild (Hintergrund- und Textfarbe) wie die Standard-Tooltips des Systems.

---

### Edge Cases

- Das Erscheinungsbild der Partitionsblöcke selbst (Farben, Schraffur, Auswahlrahmen, Rahmen des grauen Datenträgerblocks, CMD-HD-Markierung) bleibt unverändert.
- Ein dunkles oder helles Systemfarbschema: Der Tooltip folgt dem Systemschema und bleibt lesbar.
- Mausposition außerhalb eines Blocks: Wie bisher erscheint kein Tooltip.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Tooltips der Partitionsblöcke und freien Bereiche MÜSSEN mit einem nicht transparenten Hintergrund angezeigt werden.
- **FR-002**: Text und Hintergrund der Tooltips MÜSSEN ein Kontrastverhältnis von mindestens 4,5:1 haben.
- **FR-003**: Die Tooltips MÜSSEN die Hintergrund- und Textfarben der Standard-Tooltips des Systems verwenden.
- **FR-004**: Inhalt und Auslöseverhalten der Tooltips (Spec 010) MÜSSEN unverändert bleiben.
- **FR-005**: Die Darstellung der grafischen Datenträger-Ansicht (Datenträgerblock, Partitionsblöcke, Markierung, Legende) MUSS unverändert bleiben.
- **FR-006**: Ein automatisierter Test MUSS sicherstellen, dass der angezeigte Tooltip nicht mehr schwarz bzw. unlesbar ist.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In 100 % der Tooltips von Partitionsblöcken und freien Bereichen ist der Text lesbar (Kontrast ≥ 4,5:1).
- **SC-002**: Tooltips der grafischen Ansicht sind farblich nicht von Standard-Tooltips des Systems zu unterscheiden.
- **SC-003**: Alle bestehenden Tests bleiben grün; die Darstellung der Ansicht ist vor und nach der Korrektur visuell identisch (abgesehen vom Tooltip).

## Assumptions

- „Lesbar“ bedeutet: Kontrast mindestens 4,5:1 (WCAG AA für normalen Text).
- Maßgeblich ist das Standard-Tooltip-Aussehen des jeweiligen Systems; ein eigenes Tooltip-Design ist nicht gewünscht.
- Nur die Tooltips der grafischen Ansicht (Partitionsblöcke, freie Bereiche) sind betroffen; die Legende hat keine Tooltips.
