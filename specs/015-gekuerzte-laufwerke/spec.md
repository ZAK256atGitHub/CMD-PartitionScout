# Feature Specification: Gekürzt eingetragene Laufwerke („Nicht genutzt“)

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-12

**Status**: Implemented

**Input**: User description: "Gekürzt eingetragene Laufwerke („Nicht genutzt (gekürzt)“). Die Laufwerkstabelle der CMD HD ($0500, ADD DRIVE) speichert nur Startadressen; das Ende eines Laufwerks ist der Start des nächsten Eintrags bzw. die $FF-Endmarke. Ein Laufwerk kann daher hinten gekürzt eingetragen sein; seine LUN-Datei ist dann länger als sein Bereich. Bisher wird der überstehende Teil als gelber Abschnitt „Überlappt“ und mit dem Hinweis „⚠ überlappt nächsten Datenträger“ gezeigt. Neu: neutral grau als „Nicht genutzt (gekürzt)“, neutraler Hinweis „gekürzt eingetragen (N Blöcke ungenutzt)“, auch bei 1 Block; Warnung nur, wenn beim letzten Laufwerk eine Partition hinter der Endmarke liegt; Stauchung zusammen mit „Nicht gespeichert“ nach der 25-%-Regel. Nur Anzeige."

## Abgelöst oder geändert durch

Spätere Specs haben einzelne Anforderungen dieser Spec abgelöst oder geändert. Der ursprüngliche Text unten bleibt unverändert stehen; es gilt die hier genannte neue Anforderung. Abgleich mit Code und Tests: `docs/SPEC_ABDECKUNG.md` (Stand 17.12.2026).

| Anforderung | Ursprünglich (kurz) | Abgelöst oder geändert durch | Was jetzt gilt |
|---|---|---|---|
| SC-004 | `drive56` und `empty_x64sc_` unverändert | [Spec 021](../021-vice-testdaten-generator/spec.md) FR-031; [Spec 024](../024-vice-mehrere-luns/spec.md) FR-014 | Geprüft an `viele_luns` und `hinter_dateiende`. |

## Clarifications

### Session 2026-12-12

- Q: Wie soll „Nicht genutzt“ im Balken aussehen? → A: Mittelgrau mit Kreuzschraffur (unterscheidbar von „Nicht zugeordnet“ und „Nicht gespeichert“, die einfach schraffiert sind); Partitionsteile darin werden mit derselben Kreuzschraffur überlagert.
- Q: Wo erscheint der neutrale Hinweis „gekürzt eingetragen (N Blöcke ungenutzt)“? → A: In der Kopfzeile des Datenträgers wie die übrigen Hinweise, aber ohne „⚠“ und in gedämpfter grauer Schrift; ausführlich im Tooltip.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Gekürztes Laufwerk neutral darstellen (Priority: P1)

Als Benutzer möchte ich bei einer LUN-Datei, die länger ist als ihr Bereich laut Laufwerkstabelle, sehen, dass der überstehende Teil für HD-DOS einfach nicht erreichbar ist, statt eine Warnung über eine Überlappung zu bekommen, die es bei getrennten Dateien gar nicht gibt.

**Why this priority**: Kern des Features; ohne sie wirkt jedes gekürzt eingetragene Laufwerk wie ein defektes Image.

**Independent Test**: Synthetisches Set mit zwei Datenträgern: Datei von Datenträger 0 hat 100 Blöcke, der nächste Eintrag beginnt bei 60. Zeile 0 zeigt 60 Blöcke normal und 40 Blöcke „Nicht genutzt“ (grau, ohne Schraffur-Verwechslung mit „Nicht gespeichert“), den Hinweis „gekürzt eingetragen (40 Blöcke ungenutzt)“ ohne „⚠“ in grauer Schrift und nirgends „Überlappt“ oder „überlappt nächsten Datenträger“.

**Acceptance Scenarios**:

1. **Given** eine vorhandene Datei ist länger als ihr Bereich laut Laufwerkstabelle (bis zum nächsten Start bzw. bis zur Endmarke), **When** gezeichnet wird, **Then** erscheint der Teil hinter dem Bereichsende als „Nicht genutzt“ (mittelgrau, kreuzschraffiert), deutlich unterscheidbar von „Nicht gespeichert“ (grau schraffiert) und „Nicht vorhanden“ (rot schraffiert).
2. **Given** ein „Nicht genutzt“-Block, **When** die Maus darauf verweilt, **Then** zeigt der Tooltip „Nicht genutzt“, die Erklärung „hinter dem Ende laut Laufwerkstabelle, für HD-DOS nicht erreichbar“, die Startposition und die echte Größe in Blöcken und benutzerfreundlicher Einheit.
3. **Given** ein „Nicht genutzt“-Block, **When** er angeklickt wird, **Then** wird nur er ausgewählt (keine Tabellenzeile), wie bei „Nicht gespeichert“.
4. **Given** eine Datei ist länger als ihr Bereich, **When** die Zeile angezeigt wird, **Then** trägt sie in der Kopfzeile den Hinweis „gekürzt eingetragen (N Blöcke ungenutzt)“ ohne „⚠“ in gedämpfter grauer Schrift; der Tooltip erklärt, dass die Laufwerkstabelle weniger Platz einträgt, als die Datei enthält. Der Hinweis „überlappt nächsten Datenträger“ erscheint nicht mehr.
5. **Given** eine Datei ist genau 1 Block länger als ihr Bereich, **When** gezeichnet wird, **Then** gilt dieselbe Regel (1 Block „Nicht genutzt“, neutraler Hinweis „gekürzt eingetragen (1 Block ungenutzt)“).
6. **Given** der letzte Eintrag und eine bekannte Endmarke, deren Startadresse vor dem Dateiende liegt, **When** gezeichnet wird, **Then** gilt dieselbe Regel bezogen auf die Endmarke.
7. **Given** eine gültige Partitionstabelle, **When** die Legende angezeigt wird, **Then** enthält sie zusätzlich „Nicht genutzt“.

---

### User Story 2 - Partition hinter der Endmarke weiter warnen (Priority: P1)

Als Benutzer möchte ich weiterhin gewarnt werden, wenn beim letzten Datenträger eine Partition laut Partitionstabelle hinter dem Ende laut Laufwerkstabelle liegt, denn dann widersprechen sich die beiden Tabellen.

**Why this priority**: Verhindert, dass durch die neutrale Darstellung ein echter Widerspruch verschwindet.

**Independent Test**: Synthetisches Set mit einem Datenträger, Datei 100 Blöcke, Endmarke bei 60, Partition von Block 50 bis 80: Die Partition wird ganz gezeichnet, ihr Teil 60–80 ist mit dem „Nicht genutzt“-Muster überlagert, sie trägt „⚠“, und ihr Tooltip nennt den Teil hinter dem Ende der Laufwerkstabelle.

**Acceptance Scenarios**:

1. **Given** beim letzten Datenträger liegt ein Partitionsteil hinter der Endmarke, aber innerhalb der Datei, **When** gezeichnet wird, **Then** wird er als Partition gezeichnet und mit dem Muster von „Nicht genutzt“ überlagert; die Partition trägt „⚠“, ein Klick wählt die Partition.
2. **Given** ein solcher Partitionsteil, **When** die Maus darauf verweilt, **Then** nennt der Tooltip „⚠ Liegt hinter dem Ende laut Laufwerkstabelle“ und Start und Größe dieses Teils.
3. **Given** ein Partitionsteil liegt hinter dem Dateiende, **When** gezeichnet wird, **Then** gelten unverändert die Regeln aus Spec 012/013 („Nicht vorhanden“ rot, „Reicht über das Dateiende hinaus“).
4. **Given** der letzte Datenträger ist gekürzt und keine Partition liegt im ungenutzten Teil, **When** gezeichnet wird, **Then** gibt es keine Warnung (nur den neutralen Hinweis aus Story 1).

---

### User Story 3 - Große ungenutzte Bereiche stauchen (Priority: P2)

Als Benutzer möchte ich, dass ein sehr großer ungenutzter Rest (z. B. eine 1-GB-Datei, von der nur 100 MB eingetragen sind) die genutzten Partitionen nicht unsichtbar klein macht.

**Why this priority**: Lesbarkeit; setzt Story 1 voraus.

**Independent Test**: Synthetisches Set, Datei 10000 Blöcke, Bereich 1000 Blöcke: Der „Nicht genutzt“-Block nimmt 25 % (±1 Pixel) des Balkens ein und trägt „≈“; der Tooltip nennt 9000 Blöcke und „verkürzt dargestellt“.

**Acceptance Scenarios**:

1. **Given** die „Nicht gespeichert“- und „Nicht genutzt“-Blöcke ohne Partition einer Zeile wären zusammen breiter als 25 % der angezeigten Länge, **When** gezeichnet wird, **Then** werden sie gemeinsam und im gleichen Verhältnis so gestaucht, dass sie genau 25 % einnehmen (Regel aus Spec 013 FR-012, erweitert um „Nicht genutzt“).
2. **Given** ein gestauchter „Nicht genutzt“-Block, **When** er angezeigt wird, **Then** trägt er „≈“, und sein Tooltip nennt die echte Größe und „verkürzt dargestellt“.
3. **Given** mehrere Zeilen, **When** ihre Balkenbreiten verglichen werden, **Then** sind sie proportional zur angezeigten Länge nach der Stauchung.

---

### Edge Cases

- Ein Datenträger in der Mitte ist gekürzt: Der ungenutzte Teil hat keine Gesamtadresse, Partitionen hinter seinem Bereichsende gehören dem nächsten Datenträger; im ungenutzten Teil kann daher keine Partition erscheinen.
- Unbekanntes Tabellenende (keine Endmarke): Der letzte Datenträger hat kein Bereichsende, es gibt keinen „Nicht genutzt“-Teil.
- Dateien ohne Tabelleneintrag („nicht in Laufwerkstabelle“) haben keinen eigenen Bereich laut Tabelle und daher nie einen „Nicht genutzt“-Teil.
- Fehlerhafte Tabelle mit Bereich der Länge 0 oder einem Start hinter dem nächsten: Die ganze Datei ist „Nicht genutzt“; kein Absturz, keine negative Länge. Besteht die Zeile nur aus „Nicht genutzt“, wird nicht gestaucht.
- Eine Zeile enthält zugleich „Nicht gespeichert“ und „Nicht genutzt“ ist nicht möglich (Datei kürzer bzw. länger als ihr Bereich), die gemeinsame Stauchregel deckt aber beide.
- Ohne gültige Partitionstabelle bleiben die Balken grau und ohne Blöcke (Spec 010 FR-009); die Balkenlänge berücksichtigt die Stauchung trotzdem, der neutrale Hinweis erscheint trotzdem.
- Die Darstellung „Nicht genutzt“ macht keine Aussage darüber, ob die Kürzung absichtlich war.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Ist eine vorhandene Datei länger als ihr Bereich laut Laufwerkstabelle (Start bis zum nächsten Start bzw. bis zur Endmarke), MUST der Teil der Datei hinter dem Bereichsende als „Nicht genutzt“ erscheinen. Das gilt für jeden Datenträger und ab 1 Block (ersetzt 012 FR-009 für die Darstellung und 013 FR-016).
- **FR-002**: „Nicht genutzt“-Blöcke ohne Partition MUST mittelgrau mit Kreuzschraffur ohne Warnfarbe gezeichnet werden, unterscheidbar von „Nicht gespeichert“ und „Nicht vorhanden“, auswählbar (Einfachauswahl ohne Tabellenzeile) und mit Tooltip (Bezeichnung „Nicht genutzt“, Erklärung „hinter dem Ende laut Laufwerkstabelle, für HD-DOS nicht erreichbar“, Startposition, echte Größe in Blöcken und benutzerfreundlicher Einheit).
- **FR-003**: Die Darstellung „Überlappt“ und der Hinweis „überlappt nächsten Datenträger“ MUST entfallen.
- **FR-004**: Eine Zeile mit „Nicht genutzt“-Teil MUST den Hinweis „gekürzt eingetragen (N Blöcke ungenutzt)“ (bei N = 1 „1 Block ungenutzt“) tragen, in der Kopfzeile des Datenträgers ohne „⚠“ und in gedämpfter grauer Schrift; der Tooltip MUST erklären, dass die Laufwerkstabelle weniger Platz einträgt, als die Datei enthält, und der Rest für HD-DOS nicht erreichbar ist. Alle übrigen Hinweise behalten „⚠“.
- **FR-005**: Liegt beim letzten Datenträger ein Partitionsteil hinter dem Bereichsende (Endmarke), aber innerhalb der Datei, MUST er als Partition gezeichnet und mit dem Muster von „Nicht genutzt“ überlagert werden (Kreuzschraffur); die Partition MUST „⚠“ tragen, und ihr Tooltip MUST „⚠ Liegt hinter dem Ende laut Laufwerkstabelle“ mit Start und Größe dieses Teils nennen. Ein Klick wählt die Partition.
- **FR-006**: Partitionsteile hinter dem Dateiende MUST unverändert nach Spec 012/013 behandelt werden.
- **FR-007**: Die Stauchregel aus Spec 013 FR-012 MUST für die Summe aller „Nicht gespeichert“- und „Nicht genutzt“-Blöcke ohne Partition einer Zeile gelten; gestauchte „Nicht genutzt“-Blöcke MUST „≈“ tragen, ihr Tooltip die echte Größe und „verkürzt dargestellt“ nennen. Besteht die Zeile nur aus solchen Blöcken, MUST nicht gestaucht werden.
- **FR-008**: Die Legende MUST bei gültiger Partitionstabelle zusätzlich „Nicht genutzt“ (mit Kreuzschraffur) enthalten.
- **FR-009**: Die Zuordnung der Partitionen zu Datenträgern (nach Bereich laut Laufwerkstabelle) und alle Blockwerte in Tooltips und Tabelle MUST unverändert bleiben.
- **FR-010**: Keine Datei und keine Tabelle wird verändert; fehlerhafte Werte MUST ohne Absturz behandelt werden.

### Key Entities *(include if feature involves data)*

- **Nicht genutzter Bereich**: Teil einer vorhandenen Datei hinter ihrem Bereichsende laut Laufwerkstabelle; echte Länge und gegebenenfalls gestauchte Anzeigelänge.
- **Hinweis eines Datenträgers**: wie bisher, neu mit Unterscheidung Warnung (mit „⚠“) und neutraler Hinweis (ohne „⚠“).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In synthetischen Sets mit längeren Dateien als ihr Bereich (1, 40 und 9000 Blöcke Überstand, mittlerer und letzter Datenträger) erscheint in 100 % der Prüfungen weder „Überlappt“ noch „überlappt nächsten Datenträger“, sondern „Nicht genutzt“ und „gekürzt eingetragen (N Blöcke ungenutzt)“ mit korrektem N.
- **SC-002**: Liegt beim letzten Datenträger eine Partition hinter der Endmarke innerhalb der Datei, trägt sie in 100 % der Prüfungen „⚠“; ohne solche Partition enthält die Zeile in 100 % der Prüfungen kein „⚠“.
- **SC-003**: Ein „Nicht genutzt“-Anteil über 25 % wird in 100 % der Prüfungen auf 25 % (±1 Pixel) gestaucht und trägt „≈“.
- **SC-004**: `test_data/drive56/` und `test_data/empty_x64sc_.dhd` werden unverändert dargestellt (keine Datei ist dort länger als ihr Bereich).
- **SC-005**: Ein Benutzer erkennt innerhalb von 5 Sekunden, dass ein grauer „Nicht genutzt“-Block kein Fehler ist, und kann ihn von „Nicht gespeichert“ unterscheiden.

## Assumptions

- In VICE hat jedes Laufwerk eine eigene Datei; Daten zweier Laufwerke können sich daher nicht überschneiden. Der Teil hinter dem Bereichsende ist für HD-DOS nicht adressierbar (Gesamtadressen dort gehören dem nächsten Eintrag).
- Das Format erlaubt nur Kürzen am Ende eines Laufwerks, nicht am Anfang (kein Versatz-Feld); andere Fälle sind nicht Gegenstand.
- Automatische Tests erzeugen kleine synthetische Sets; Tests mit `test_data/drive56/` werden übersprungen, wenn der Ordner fehlt.

## Out of Scope

- Erkennen, ob eine Kürzung absichtlich war
- Erkennen verschobener Partitionen nach nachträglicher Kürzung eines mittleren Laufwerks
- Ändern der Laufwerkstabelle, der Partitionstabelle oder von Dateien
