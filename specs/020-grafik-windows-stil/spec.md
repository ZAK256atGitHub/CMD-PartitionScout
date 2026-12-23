# Feature Specification: Grafikbereich im Stil der Windows-Datenträgerverwaltung

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-13

**Status**: Implemented

**Input**: User description: "Erstelle ein neues Feature, in dem das Aussehen des Grafikbereichs angepasst wird. Das Aussehen soll sich optisch an die Windows-Datenträgerverwaltung anlehnen, sie aber nicht unbedingt 1:1 kopieren (siehe beigefügtes Bild). Die bisherigen Funktionen sollen erhalten bleiben."

## Abgelöst oder geändert durch

Spätere Specs haben einzelne Anforderungen dieser Spec abgelöst oder geändert. Der ursprüngliche Text unten bleibt unverändert stehen; es gilt die hier genannte neue Anforderung. Abgleich mit Code und Tests: `docs/SPEC_ABDECKUNG.md` (Stand 17.12.2026).

| Anforderung | Ursprünglich (kurz) | Abgelöst oder geändert durch | Was jetzt gilt |
|---|---|---|---|
| SC-003 | `drive56` und `empty_x64sc_`: alles an denselben Stellen | [Spec 021](../021-vice-testdaten-generator/spec.md) FR-031; [Spec 024](../024-vice-mehrere-luns/spec.md) FR-014 | Die Grafiktests laufen mit `viele_luns` und `hinter_dateiende`; der Vergleich „wie vor der Änderung“ ist nicht mehr nachprüfbar. |

## Clarifications

### Session 2026-12-13

- Q: Wie sollen die Datenträgerzeilen aufgebaut sein? → A: Windows-ähnlich: weißer Hintergrund, die Zeilen liegen direkt untereinander und sind durch eine dünne Linie getrennt; links ein grau hinterlegtes Infofeld, rechts der Balken. Die einzelnen Kästen mit Abstand auf grauem Grund entfallen.
- Q: Wie sollen die Partitionsblöcke aussehen? → A: Oben eine farbige Leiste in der Typfarbe, darunter ein heller Körper mit dem Text.
- Q: Wie breit soll der Balken eines Datenträgers sein? → A: Unverändert proportional zum größten Datenträger.
- Q: Bleiben die Typfarben? → A: Ja, die bisherigen Pastellfarben je Typ bleiben unverändert.
- Q: Wie sehen die Sonderbereiche aus? → A: Eigene Leistenfarbe plus die heutige Schraffur im Körper. Leistenfarben: „Nicht zugeordnet“ Schwarz, „Nicht gespeichert“ und „Nicht genutzt“ Dunkelgrau, „Nicht vorhanden“ Rot.
- Q: Wie wird ein ausgewählter Block markiert? → A: Wie heute (Punktraster und dicker Rahmen in der Hervorhebungsfarbe).
- Q: Was zeigt das Infofeld? → A: Inhalt wie heute, dazu ein kleines Laufwerkssymbol vor „Datenträger N“; grau hinterlegt.
- Q: Was geschieht mit der Legende? → A: Zwei Zeilen und Tooltips bleiben; die Kästchen zeigen den neuen Stil (Leistenfarbe bzw. Schraffur).
- Q: Wie wird der CMD-HD-Marker gezeichnet? → A: Wie heute als rote Linie über die volle Höhe (Leiste und Körper), über allen Blöcken.
- Q: Wie wird ein markierter Datenträger (Spec 014) gekennzeichnet? → A: Wie heute mit einem Rahmen in der Hervorhebungsfarbe um das Infofeld.
- Q: Gibt es Abstände zwischen benachbarten Blöcken? → A: Ja, schmale Fugen von etwa 2 px; die Mindestbreite von 6 px bleibt.
- Q: Gilt die Schraffur teilweise nicht gespeicherter/vorhandener Teile einer Partition auch in der Leiste? → A: Nein, nur im Körper; die Leiste zeigt durchgehend die Typfarbe.
- Q: Folgt der Grafikbereich einem dunklen Systemdesign? → A: Nein, er bleibt immer hell. Ein Dunkelmodus wird gegebenenfalls in einem späteren Feature ergänzt.
- Q: Was bewirkt ein Klick genau auf eine Fuge? → A: Nichts; kein Block wird gewählt, eine bestehende Auswahl bleibt erhalten.
- Q: Wie sieht das Laufwerkssymbol aus? → A: Schlichte, selbst gezeichnete Festplatte (graues Rechteck mit Leiste), ähnlich dem Windows-Symbol, aber eigen gestaltet.

### Session 2026-12-13 (Nachtrag)

- Q: Der große Block „≈ Nicht gespeichert“ in `empty_x64sc_.dhd` wirkt, als gehöre er zu einer Partition. Wie soll das klarer werden? → A: Ein eigener Block „Nicht gespeichert“ gehört nie zu einer Partition (nicht gespeicherte Teile einer Partition werden in deren Block schraffiert). Der Block bekommt in der freien mittleren Zeile „Keiner Partition zugeordnet“; der Tooltip erhält nach der Bezeichnung die Zeile „Keiner Partition zugeordnet; liegt hinter dem Dateiende innerhalb des Laufwerks laut Laufwerkstabelle“; der Legendeneintrag behält seinen Namen, sein Tooltip wird um diesen Unterschied ergänzt.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Vertrautes Erscheinungsbild der Datenträgerzeilen (Priority: P1)

Als Benutzer möchte ich die Datenträger in einer Darstellung sehen, die an die Windows-Datenträgerverwaltung erinnert, damit ich mich ohne Einarbeitung zurechtfinde: jede Zeile ein Datenträger, links ein graues Infofeld mit Laufwerkssymbol, rechts der Balken mit den Partitionen.

**Why this priority**: Der Zeilenaufbau bestimmt das Gesamtbild des Grafikbereichs und ist ohne die übrigen Änderungen sichtbar und nutzbar.

**Independent Test**: `drive56.dhd` öffnen und prüfen, dass die Datenträger auf weißem Grund direkt untereinander stehen, durch dünne Linien getrennt sind, links je ein grau hinterlegtes Infofeld mit Laufwerkssymbol vor „Datenträger N“ haben und rechts den Balken.

**Acceptance Scenarios**:

1. **Given** eine Projektdatei ist geöffnet, **When** der Grafikbereich angezeigt wird, **Then** hat er einen weißen Hintergrund und die Datenträgerzeilen liegen ohne Zwischenraum untereinander, getrennt durch je eine dünne Linie.
2. **Given** eine Datenträgerzeile ist sichtbar, **When** ihr Infofeld betrachtet wird, **Then** ist es grau hinterlegt und zeigt ein kleines Laufwerkssymbol vor „Datenträger N“, darunter wie bisher ID/LUN, Dateiname, Größe bzw. Bereich und Hinweise in derselben Reihenfolge und Farbgebung (Warnhinweise rot mit „⚠“, neutrale Hinweise grau).
3. **Given** ein Datenträger ist größer als ein anderer, **When** beide Balken verglichen werden, **Then** sind ihre Breiten wie bisher proportional zum größten Datenträger.
4. **Given** viele Datenträger sind vorhanden, **When** sie nicht in den Bereich passen, **Then** scrollt der Bereich wie bisher senkrecht, ohne waagerechte Scrollleiste, und das Fenster wird dadurch nicht breiter.
5. **Given** der Benutzer klickt auf ein Infofeld oder wählt im Reiter „DevBlock“ ein Laufwerk, **When** die Markierung gesetzt wird, **Then** erhält das Infofeld wie bisher einen Rahmen in der Hervorhebungsfarbe und die Zeile wird bei Bedarf sichtbar gescrollt.

---

### User Story 2 - Partitionsblöcke mit Farbleiste (Priority: P1)

Als Benutzer möchte ich Partitionen als Blöcke mit farbiger Leiste oben und hellem Körper darunter sehen, damit der Typ auf einen Blick an der Leiste erkennbar ist und der Text auf ruhigem, hellem Grund gut lesbar bleibt.

**Why this priority**: Der Blockstil ist der Kern der optischen Anlehnung an das Vorbild.

**Independent Test**: `empty_x64sc_.dhd` öffnen und prüfen, dass jede Partition oben eine Leiste in ihrer bisherigen Typfarbe hat, darunter einen hellen Körper mit Nummer/Name, Typ und Größe, und dass zwischen benachbarten Blöcken eine schmale Fuge liegt.

**Acceptance Scenarios**:

1. **Given** eine Partition ist sichtbar, **When** ihr Block betrachtet wird, **Then** trägt er oben eine Leiste in der bisherigen Typfarbe und darunter einen hellen Körper mit Beschriftung (Nummer: Name, Typ, Größe) wie bisher; nicht passender Text wird abgeschnitten.
2. **Given** zwei Blöcke grenzen aneinander, **When** sie gezeichnet werden, **Then** liegt zwischen ihnen eine schmale Fuge von etwa 2 px in der Hintergrundfarbe; Blöcke überlappen nie und bleiben innerhalb des Balkens. Ein Klick auf die Fuge bewirkt nichts.
3. **Given** eine Partition ist proportional schmaler als 6 px, **When** sie gezeichnet wird, **Then** erhält sie weiterhin die Mindestbreite von 6 px (ohne Fuge gerechnet).
4. **Given** eine Partition reicht über das Dateiende hinaus, **When** sie gezeichnet wird, **Then** ist sie wie bisher mit „⚠“ in der Beschriftung und auffälliger roter gestrichelter Umrandung gekennzeichnet.
5. **Given** der CMD-HD-Marker ist sichtbar, **When** Partitionen gezeichnet sind, **Then** liegt die rote Linie wie bisher über die volle Höhe (Leiste und Körper) über allen Blöcken, innerhalb des Blocks, der ihre Byteposition enthält.
6. **Given** eine Partition ist nur teilweise gespeichert oder vorhanden, **When** ihr Block gezeichnet wird, **Then** werden die betroffenen Teile wie bisher ab ihrer proportionalen Position im Körper mit der passenden Schraffur überlagert; die Leiste zeigt durchgehend die Typfarbe.

---

### User Story 3 - Sonderbereiche im neuen Stil (Priority: P2)

Als Benutzer möchte ich „Nicht zugeordnet“, „Nicht gespeichert“, „Nicht genutzt“ und „Nicht vorhanden“ ebenfalls mit Leiste und Körper sehen, damit sie zum neuen Bild passen, aber durch Leistenfarbe und Schraffur klar von Partitionen unterscheidbar bleiben.

**Why this priority**: Ergänzt den neuen Blockstil; die Sonderbereiche sind auch heute schon erkennbar.

**Independent Test**: `drive56.dhd` öffnen: Der Bereich vor der Systempartition zeigt eine schwarze Leiste und die heutige Schraffur; der fehlende Datenträger 1 zeigt eine rote Leiste und rote Schraffur. `empty_x64sc_.dhd` öffnen: „Nicht gespeichert“ zeigt eine dunkelgraue Leiste und die heutige Schraffur.

**Acceptance Scenarios**:

1. **Given** ein Bereich „Nicht zugeordnet“ ist sichtbar, **When** er gezeichnet wird, **Then** hat er eine schwarze Leiste und im Körper die heutige Schraffur.
2. **Given** ein Bereich „Nicht gespeichert“ oder „Nicht genutzt“ ist sichtbar, **When** er gezeichnet wird, **Then** hat er eine dunkelgraue Leiste und im Körper seine heutige Schraffur.
3. **Given** ein Bereich „Nicht vorhanden“ ist sichtbar, **When** er gezeichnet wird, **Then** hat er eine rote Leiste und im Körper die heutige rote Schraffur.
4. **Given** ein Sonderbereich ist verkürzt dargestellt, **When** er beschriftet wird, **Then** trägt er wie bisher das Zeichen „≈“ vor der Bezeichnung.
5. **Given** ein eigener Block „Nicht gespeichert“ ist sichtbar, **When** er beschriftet wird bzw. der Mauszeiger darauf verweilt, **Then** steht in der zweiten Zeile „Keiner Partition zugeordnet“ und der Tooltip nennt direkt nach der Bezeichnung, dass der Bereich keiner Partition zugeordnet ist und hinter dem Dateiende innerhalb des Laufwerks laut Laufwerkstabelle liegt.

---

### User Story 4 - Auswahl, Tooltips und Legende unverändert nutzbar (Priority: P2)

Als Benutzer möchte ich, dass Auswahl, Tooltips, Verknüpfung mit der Tabelle und die Legende genauso funktionieren wie bisher, damit die neue Optik keine gewohnte Funktion kostet.

**Why this priority**: Sichert die ausdrückliche Vorgabe, dass alle bisherigen Funktionen erhalten bleiben.

**Independent Test**: `drive56.dhd` öffnen, Block von Partition 1 anklicken (Block und Tabellenzeile markiert), Tabellenzeile 0 anklicken (nur Block/Zeile 0 markiert), Esc drücken (nichts markiert), über Blöcke und Legendeneinträge fahren (Tooltips wie bisher), im Reiter „Analyse“ ein Sprungziel auf eine Partition anklicken (Block markiert und sichtbar).

**Acceptance Scenarios**:

1. **Given** ein Block wird angeklickt oder über Tabelle bzw. Analyse-Log ausgewählt, **When** die Auswahl angezeigt wird, **Then** ist er wie bisher mit Punktraster und dickem Rahmen in der Hervorhebungsfarbe über den ganzen Block (Leiste und Körper) markiert; es ist höchstens ein Element ausgewählt.
2. **Given** ein Element ist ausgewählt, **When** Esc gedrückt oder die Datei geschlossen bzw. ersetzt wird, **Then** ist nichts mehr ausgewählt.
3. **Given** der Mauszeiger verweilt auf einem Block (auch auf der Leiste oder einer Fuge-nahen Kante), **When** der Tooltip erscheint, **Then** zeigt er dieselben Angaben wie bisher.
4. **Given** die Legende ist sichtbar, **When** sie betrachtet wird, **Then** hat sie wie bisher zwei Zeilen (Partitionstypen, Sonderbereiche) mit Tooltips, und jedes Kästchen zeigt den neuen Stil: bei Partitionstypen die Leistenfarbe, bei Sonderbereichen Leistenfarbe und Schraffur so, dass es dem Block im Balken entspricht.
5. **Given** keine Datei mit gültiger Partitionstabelle ist geöffnet, **When** der Grafikbereich angezeigt wird, **Then** ist die Legende wie bisher ausgeblendet.

---

### Edge Cases

- Ein Balken ist so schmal, dass Fugen und Mindestbreiten nicht für alle Blöcke reichen: Blöcke werden wie bisher verkleinert, nie mit negativer Breite oder überlappend gezeichnet; Fugen dürfen dann entfallen.
- Ein Block ist schmaler als die Fuge plus Rahmen: Er bleibt sichtbar (mindestens Leiste erkennbar) und anklickbar.
- Ein Klick genau auf eine Fuge wählt keinen Block aus und hebt eine bestehende Auswahl nicht auf.
- Ohne gültige Partitionstabelle bleibt der Balken wie bisher ohne Blöcke (nur heller Platzhalter mit CMD-HD-Marker); er fügt sich in den neuen Zeilenstil ein.
- Ein Datenträger hat viele Hinweise: Das Infofeld wächst in der Höhe wie bisher, die Zeile wächst mit, Trennlinien bleiben durchgehend.
- Sehr lange Dateinamen werden im Infofeld wie bisher abgeschnitten, der volle Name steht im Tooltip.
- Bei dunklem Systemdesign: Der Grafikbereich bleibt hell (weißer Hintergrund, graues Infofeld, schwarze Schrift); ein Dunkelmodus ist nicht Teil dieses Features.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Der Grafikbereich MUSS einen weißen Hintergrund haben; die Datenträgerzeilen MÜSSEN ohne Zwischenraum untereinander liegen und durch je eine dünne Trennlinie getrennt sein.
- **FR-002**: Jede Zeile MUSS links ein grau hinterlegtes Infofeld und rechts den Balken enthalten; die Breite des Infofelds bleibt für alle Zeilen gleich.
- **FR-003**: Das Infofeld MUSS ein kleines Laufwerkssymbol vor „Datenträger N“ zeigen und darunter unverändert ID/LUN, Dateiname, Größe bzw. Bereich und Hinweise (Reihenfolge, Farben, Tooltips wie bisher).
- **FR-004**: Die Markierung eines Datenträgers (Klick aufs Infofeld, Auswahl im Reiter „DevBlock“, Sprung aus dem Analyse-Log) MUSS wie bisher als Rahmen in der Hervorhebungsfarbe um das Infofeld erscheinen.
- **FR-005**: Jeder Partitionsblock MUSS aus einer farbigen Leiste oben in der bisherigen Typfarbe und einem hellen Körper darunter bestehen; die Beschriftung steht im Körper.
- **FR-006**: Die bisherigen Typfarben MÜSSEN unverändert bleiben.
- **FR-007**: Sonderbereiche MÜSSEN ebenfalls Leiste und Körper haben; die Leistenfarbe ist Schwarz für „Nicht zugeordnet“, Dunkelgrau für „Nicht gespeichert“ und „Nicht genutzt“, Rot für „Nicht vorhanden“; der Körper zeigt die jeweilige heutige Schraffur.
- **FR-008**: Zwischen benachbarten Blöcken MUSS eine Fuge von etwa 2 px liegen; die Mindestbreite eines Blocks von 6 px, die proportionale Lage, Überlappungsfreiheit und das Verbleiben innerhalb des Balkens MÜSSEN erhalten bleiben.
- **FR-009**: Die Balkenbreite eines Datenträgers MUSS wie bisher proportional zum größten Datenträger berechnet werden.
- **FR-010**: Die Auswahl eines Blocks MUSS wie bisher mit Punktraster und dickem Rahmen in der Hervorhebungsfarbe über den ganzen Block dargestellt werden; Einfachauswahl, Verknüpfung mit der Partitionstabelle, Esc und Zurücksetzen beim Schließen/Ersetzen bleiben unverändert.
- **FR-011**: Der CMD-HD-Marker MUSS wie bisher als rote Linie über die volle Höhe (Leiste und Körper), über allen Blöcken und innerhalb des Blocks seiner Byteposition gezeichnet werden.
- **FR-012**: Die Warnkennzeichnung abgeschnittener Partitionen („⚠“ und rote gestrichelte Umrandung) MUSS erhalten bleiben.
- **FR-013**: Teilweise nicht gespeicherte, nicht genutzte oder nicht vorhandene Teile einer Partition MÜSSEN wie bisher ab ihrer proportionalen Position im Körper mit der passenden Schraffur überlagert werden; die Leiste MUSS durchgehend die Typfarbe zeigen.
- **FR-014**: Tooltips der Blöcke MÜSSEN unverändert bleiben und über dem ganzen Block (Leiste und Körper) erscheinen; über einer Fuge erscheint kein Tooltip.
- **FR-015**: Die Legende MUSS zwei Zeilen und ihre Tooltips behalten; ihre Kästchen MÜSSEN den neuen Stil wiedergeben (Partitionstypen: Leistenfarbe; Sonderbereiche: Leistenfarbe und Schraffur).
- **FR-016**: Senkrechtes Scrollen ohne waagerechte Scrollleiste, das Nicht-Vergrößern des Fensters durch den Grafikbereich, der ziehbare Trenner (Spec 019) und die Sprungziele aus dem Analyse-Log MÜSSEN unverändert funktionieren.
- **FR-017**: Der Grafikbereich MUSS unabhängig vom Systemdesign hell dargestellt werden (weißer Hintergrund, graues Infofeld, schwarze Schrift). *(Abgelöst am 23.12.2026 durch Spec 041: Der Grafikbereich folgt dem Systemdesign; die Farben dieser Spec gelten im hellen Modus, im dunklen nur die Typfarben.)*
- **FR-018**: Ein Klick auf eine Fuge DARF keinen Block auswählen und DARF eine bestehende Auswahl NICHT aufheben.
- **FR-019**: Das Analyse-Log ist von diesem Feature nicht betroffen: Es ändert sich nur die Darstellung, nicht die Auswertung der Datei; es gibt keine neuen oder geänderten Log-Einträge und keine neuen Glossarbegriffe. Der Abdeckungstest (jeder Hinweis der Ansichten steht im Log) MUSS weiterhin bestehen.

- **FR-020**: Ein eigener Block „Nicht gespeichert“ MUSS in der zweiten Beschriftungszeile „Keiner Partition zugeordnet“ zeigen; sein Tooltip MUSS nach der Bezeichnung die Zeile „Keiner Partition zugeordnet; liegt hinter dem Dateiende innerhalb des Laufwerks laut Laufwerkstabelle“ enthalten. Der Legendeneintrag behält den Namen „Nicht gespeichert“; sein Tooltip MUSS ergänzen, dass ein solcher Block zu keiner Partition gehört und nicht gespeicherte Teile einer Partition in deren Block schraffiert sind. Das Analyse-Log ist nicht betroffen (der Begriff kommt dort nicht vor).

### Key Entities

- **Datenträgerzeile**: Eine Zeile im Grafikbereich je Datenträger, bestehend aus Infofeld und Balken.
- **Block**: Partition oder Sonderbereich im Balken, bestehend aus Leiste (Typ- bzw. Bereichsfarbe) und Körper (Beschriftung, ggf. Schraffur).
- **Leistenfarbe**: Farbe der Leiste; bei Partitionen die bisherige Typfarbe, bei Sonderbereichen Schwarz, Dunkelgrau oder Rot.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Ein Betrachter, der die Windows-Datenträgerverwaltung kennt, erkennt den Aufbau (Zeile je Datenträger, Infofeld links, Blöcke mit Farbleiste rechts) ohne Erklärung wieder.
- **SC-002**: 100 % der bisherigen automatisierten Tests zu Grafik, Auswahl, Legende, Marker und Analyse-Log bestehen weiterhin (ggf. an neue Farben/Maße angepasst, nicht an geändertes Verhalten).
- **SC-003**: Bei `drive56.dhd` und `empty_x64sc_.dhd` sind alle Blöcke, Beschriftungen, Warnkennzeichnungen und der Marker an denselben Stellen sichtbar wie vor der Änderung (Abweichungen nur durch die Fugen, höchstens wenige Pixel je Block).
- **SC-004**: Jeder Partitionstyp und jeder Sonderbereich ist allein anhand der Leistenfarbe (und bei Sonderbereichen der Schraffur) eindeutig dem passenden Legendeneintrag zuzuordnen.
- **SC-005**: Die Beschriftung mit drei Zeilen (Name, Typ, Größe) passt bei Standardschrift vollständig in den Körper eines ausreichend breiten Blocks.

## Assumptions

- Die Leiste ist etwa 8–10 px hoch; der Körper nimmt den Rest der Blockhöhe ein. Die Gesamthöhe des Balkens darf leicht wachsen, damit drei Textzeilen im Körper Platz haben.
- Der „helle Körper“ von Partitionen ist weiß bzw. nahezu weiß; die Schrift ist schwarz.
- Die Fugen haben die Hintergrundfarbe der Zeile (weiß).
- Ein Dunkelmodus folgt gegebenenfalls in einem späteren Feature.
- Der obere Bereich (Reiter „Partitionen“, „DevBlock“, „Analyse“) ist nicht Teil dieses Features.
- Die Legende bleibt unter der Datenträgeransicht im unteren Bereich.
- Keine neuen Tastenkürzel oder Kontextmenüs.
