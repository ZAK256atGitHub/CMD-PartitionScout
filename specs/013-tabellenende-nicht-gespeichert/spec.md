# Feature Specification: Ende der Laufwerkstabelle und „Nicht gespeichert“-Bereiche

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-12

**Status**: Implemented

**Input**: User description: "Nachbesserung zu Feature 012 (specs/012-cmd-hd-scsi-luns), geprüft gegen docs/cbmHDscsi64_Forum64_KI Zusammenfassung.md Kap. 5: (1) Ende der Laufwerkstabelle über den ersten $FF-Eintrag auswerten, (2) neue Kategorie „Nicht gespeichert“ mit gestauchter Darstellung, (4) 1-Block-Lücken zwischen Geräten still tolerieren."

## Abgelöst oder geändert durch

Spätere Specs haben einzelne Anforderungen dieser Spec abgelöst oder geändert. Der ursprüngliche Text unten bleibt unverändert stehen; es gilt die hier genannte neue Anforderung. Abgleich mit Code und Tests: `docs/SPEC_ABDECKUNG.md` (Stand 17.12.2026).

| Anforderung | Ursprünglich (kurz) | Abgelöst oder geändert durch | Was jetzt gilt |
|---|---|---|---|
| FR-016 | 1 Block zu lange Datei: „überlappt nächsten Datenträger“ | [Spec 015](../015-gekuerzte-laufwerke/spec.md) FR-001, FR-003, FR-004 | Auch ein Block Überstand erscheint als „Nicht genutzt“ mit „gekürzt eingetragen (1 Block ungenutzt)“. |
| SC-001 | `drive56.dhd` allein: letzte Zeile 112640 Blöcke | [Spec 024](../024-vice-mehrere-luns/spec.md) FR-011a | Geprüft an `viele_luns.dhd` allein. |
| SC-002 | `drive56.s67` bei Block 3160064 | [Spec 024](../024-vice-mehrere-luns/spec.md) FR-011a | Geprüft an `viele_luns`. |
| SC-003 | `empty_x64sc_`: „Nicht gespeichert“ mit 25 % | [Spec 021](../021-vice-testdaten-generator/spec.md) FR-008, FR-031 | Geprüft an `hinter_dateiende`. |

## Clarifications

### Session 2026-12-12

- Q: Welcher Umfang? → A: Nur die Punkte 1 (Tabellenende), 2 („Nicht gespeichert“ und Skalierung) und 4 (1-Block-Lücke). Eigenständige Wechselmedien, die Anzeige von $05E1/$05E2/$05E4, 3-Byte-Partitionsgrößen, ein Hinweis bei Überschreitung von 24 Bit und eine Vereinheitlichung der Begriffe gehören nicht dazu.
- Q: Soll die 55-Geräte-Grenze irgendwo genannt werden? → A: Nein, nirgends.
- Q: Begriff „Laufwerkstabelle“ oder „Gerätetabelle“? → A: Es bleibt bei „Laufwerkstabelle“.
- Q: Wo endet die Laufwerkstabelle? → A: Am ersten Slot (0–55), dessen ID-Byte $FF ist; Geräte stehen nur in den Slots 0–54, Slot 55 ($0537) kann nur die Endmarke sein. Seine Startadresse ist das Ende des letzten Geräts; alle späteren Slots werden ignoriert. Enthält auch Slot 55 kein $FF (keine Endmarke in den Slots 0–55), ist das Ende unbekannt (Verhalten wie bisher), und Datenträger 0 zeigt „⚠ Laufwerkstabelle ohne Endmarke“.
- Q: Wo gilt „Nicht gespeichert“? → A: Hinter dem Dateiende jeder vorhandenen Datei, innerhalb ihres Bereichs laut Laufwerkstabelle, auf jedem Datenträger. „Nicht vorhanden“ bleibt für fehlende Dateien und für Bereiche jenseits des Tabellenendes.
- Q: Wie sieht „Nicht gespeichert“ aus? → A: Grau schraffiert, als eigener auswählbarer Block mit Tooltip und Legendeneintrag. Partitionsteile darin werden grau statt rot überlagert, das ⚠ „reicht über das Dateiende hinaus“ bleibt.
- Q: Skalierung? → A: Nur „Nicht gespeichert“ wird gestaucht. Wäre der Bereich breiter als 25 % des Balkens, wird er auf 25 % gestaucht und mit „≈“ markiert; der Tooltip nennt die echte Größe. „Nicht vorhanden“ und alles andere bleibt linear. Die Balkenbreiten zwischen den Zeilen beziehen sich auf die gestauchte Länge.
- Q: 1-Block-Lücke? → A: Ist eine vorhandene Datei genau 1 Block kürzer als ihr Bereich, wird der Block nicht gezeichnet und es erscheint kein Hinweis. Ab 2 Blöcken gilt die normale Regel. Eine um 1 Block zu lange Datei gilt weiterhin als Überlappung.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ende der Laufwerkstabelle richtig auswerten (Priority: P1)

Als Benutzer möchte ich, dass der letzte Eintrag der Laufwerkstabelle seine echte Größe bekommt (bis zur Endmarke), damit eine fehlende letzte Datei und der Bereich des letzten Datenträgers richtig dargestellt werden.

**Why this priority**: Grundlage für alle weiteren Punkte; ohne das Tabellenende fehlt beim letzten Datenträger die Größe.

**Independent Test**: `test_data/drive56.dhd` ohne LUN-Dateien öffnen: 55 Zeilen, die letzte (ID 6 · LUN 6) zeigt „Datei fehlt“ mit einem vollständig „Nicht vorhanden“-Balken von 3160064 − 3047424 = 112640 Blöcken statt „Größe unbekannt“.

**Acceptance Scenarios**:

1. **Given** die Laufwerkstabelle hat im Slot k (0 ≤ k ≤ 55) das erste ID-Byte $FF, **When** die `.dhd` geöffnet wird, **Then** werden nur die Slots vor k als Datenträger gelesen und die Startadresse von Slot k gilt als Tabellenende.
2. **Given** hinter dem ersten $FF folgen weitere Slots mit Werten (z. B. ein zweites $FF in `empty_x64sc_.dhd`), **When** geöffnet wird, **Then** haben diese Slots keinen Einfluss.
3. **Given** die Datei des letzten Tabelleneintrags fehlt und das Tabellenende ist bekannt, **When** geöffnet wird, **Then** zeigt die Zeile „Datei fehlt“ mit einem „Nicht vorhanden“-Balken vom Start des Eintrags bis zum Tabellenende.
4. **Given** die Slots 0–55 enthalten kein $FF, **When** geöffnet wird, **Then** werden die gültigen Einträge der Slots 0–54 gelesen, das Tabellenende ist unbekannt (Verhalten wie in Feature 012), und Datenträger 0 zeigt „⚠ Laufwerkstabelle ohne Endmarke“ mit ausführlichem Tooltip.
5. **Given** eine Datei hat keinen Tabelleneintrag (z. B. `drive56.s67`), **When** angeordnet wird, **Then** beginnt sie frühestens am Tabellenende.
6. **Given** eine Partition reicht über das Tabellenende hinaus, **When** gezeichnet wird, **Then** reicht der Balken des letzten Datenträgers bis zum Partitionsende, und der Teil hinter dem Tabellenende ist „Nicht vorhanden“.

---

### User Story 2 - „Nicht gespeichert“ von „Nicht vorhanden“ unterscheiden (Priority: P1)

Als Benutzer möchte ich sehen, welcher Bereich laut Laufwerkstabelle zu einer vorhandenen Datei gehört, aber nicht in ihr gespeichert ist (VICE liest dort mit fester Größe Nullen), getrennt von wirklich fehlenden Bereichen, und ihn auch bei sehr großen Bereichen sinnvoll dargestellt bekommen.

**Why this priority**: Ohne die Unterscheidung wirkt ein typisches, absichtlich kurzes VICE-Image wie ein Fehler, und ohne Stauchung sind seine Partitionen unsichtbar klein.

**Independent Test**: `test_data/empty_x64sc_.dhd` öffnen: Hinter den Partitionen folgt ein grau schraffierter „Nicht gespeichert“-Block mit „≈“, der höchstens 25 % des Balkens einnimmt; der Teil von Partition 3 hinter dem Dateiende (Blöcke 66590–67407) ist grau überlagert und die Partition trägt „⚠“.

**Acceptance Scenarios**:

1. **Given** eine vorhandene Datei ist mindestens 2 Blöcke kürzer als ihr Bereich laut Laufwerkstabelle, **When** gezeichnet wird, **Then** erscheint der Rest bis zum Bereichsende als „Nicht gespeichert“ (grau schraffiert), nicht als „Nicht vorhanden“.
2. **Given** die Datei eines Tabelleneintrags fehlt, **When** gezeichnet wird, **Then** ist ihr Bereich weiterhin „Nicht vorhanden“ (rot schraffiert).
3. **Given** ein „Nicht gespeichert“-Block ohne Partition, **When** er angeklickt wird bzw. die Maus darauf verweilt, **Then** wird nur er ausgewählt (keine Tabellenzeile) bzw. der Tooltip zeigt „Nicht gespeichert“, eine kurze Erklärung (VICE liefert dort Nullen), Startposition und echte Größe in Blöcken und benutzerfreundlicher Einheit.
4. **Given** ein Partitionsteil liegt hinter dem Dateiende im eigenen Bereich, **When** gezeichnet wird, **Then** wird er als Partition gezeichnet und grau schraffiert überlagert; die Partition behält „⚠“, ein Klick wählt die Partition, der Tooltip nennt den nicht gespeicherten Teil.
5. **Given** die „Nicht gespeichert“-Blöcke ohne Partition einer Zeile wären zusammen breiter als 25 % ihres Balkens, **When** gezeichnet wird, **Then** werden sie gemeinsam so gestaucht, dass sie genau 25 % einnehmen, und jeder gestauchte Block trägt die Markierung „≈“; der Tooltip nennt die echte Größe und den Zusatz „verkürzt dargestellt“.
6. **Given** mehrere Zeilen, **When** ihre Balkenbreiten verglichen werden, **Then** sind sie proportional zur angezeigten Länge nach der Stauchung.
7. **Given** eine gültige Partitionstabelle, **When** die Legende angezeigt wird, **Then** enthält sie zusätzlich „Nicht gespeichert“.

---

### User Story 3 - 1-Block-Abstände still tolerieren (Priority: P2)

Als Benutzer möchte ich, dass der eine leere Block, den das CMD-Utility ADD DRIVE zwischen zwei Geräten lässt, nicht als Auffälligkeit erscheint.

**Why this priority**: Kosmetik gegen Fehlalarme; setzt Story 1 und 2 voraus.

**Independent Test**: Ein synthetisches Set mit Tabellenstarts im Abstand „Dateigröße + 1 Block“ öffnen: kein „Nicht gespeichert“- oder „Nicht vorhanden“-Block und kein Hinweis; jeder Balken endet am Dateiende.

**Acceptance Scenarios**:

1. **Given** eine vorhandene Datei ist genau 1 Block kürzer als ihr Bereich (bis zum nächsten Start oder bis zum Tabellenende), **When** gezeichnet wird, **Then** endet ihr Balken am Dateiende, ohne zusätzlichen Block und ohne Hinweis.
2. **Given** eine Datei ist 2 oder mehr Blöcke kürzer als ihr Bereich, **When** gezeichnet wird, **Then** gilt die Regel aus Story 2.
3. **Given** eine Datei ist genau 1 Block länger als ihr Bereich, **When** gezeichnet wird, **Then** erscheint weiterhin „überlappt nächsten Datenträger“.
4. **Given** eine Partition liegt im tolerierten Block, **When** gezeichnet wird, **Then** wird sie wie jede Partition hinter dem Dateiende behandelt (grau überlagert, „⚠“).

---

### Edge Cases

- Slot 0 enthält bereits $FF: Die Tabelle hat keine Einträge, ihre Startadresse ist trotzdem das Tabellenende; die `.dhd` bleibt Datenträger 0 an Position 0 mit dem Bereich bis zum Tabellenende.
- Das Tabellenende liegt vor oder auf dem Start eines Eintrags (fehlerhafte Tabelle): kein Absturz; der Bereich eines solchen Eintrags wird nicht negativ, und es entsteht kein „Nicht gespeichert“-Block mit negativer Länge.
- Eine Zeile besteht nur aus „Nicht gespeichert“ (z. B. 0-Byte-Datei mit Tabellenbereich): Es wird nicht gestaucht, weil es nichts gibt, wovon 25 % berechnet werden könnten.
- Die Stauchung ändert keine Blockwerte in Tooltips, Tabelle oder Positionen der Partitionen; nur die Breite wird verändert.
- Die Mindestbreite, die Überlappungsfreiheit und das Abschneiden von Beschriftungen aus Spec 010 gelten weiter; ein gestauchter Block bleibt auch bei Mindestbreite mit „≈“ erkennbar, wenn Platz dafür ist.
- Ohne gültige Partitionstabelle bleiben die Balken grau und ohne Blöcke wie bisher (Spec 010 FR-009); die Balkenlänge berücksichtigt die Verkürzung von „Nicht gespeichert“ trotzdem.
- Ein Tabellenende, das nicht hinter dem höchsten Start eines gültigen Eintrags liegt, ist unbrauchbar und wird wie ein unbekanntes Ende behandelt, ohne Hinweis.
- Die `.dhd` ohne Laufwerkstabelle (keine Signatur): kein Tabellenende, kein „Nicht gespeichert“, Verhalten wie bisher.
- Mit `test_data/drive56/` (alle Dateien vorhanden, Abstände genau der Dateigröße) entsteht nirgends „Nicht gespeichert“; `drive56.s67` beginnt bei 3160064.

## Requirements *(mandatory)*

### Functional Requirements

**Laufwerkstabelle**

- **FR-001**: Die Anwendung MUST die Slots 0–55 der Laufwerkstabelle der Reihe nach lesen (Geräte nur in 0–54) und beim ersten Slot mit ID-Byte $FF aufhören; dessen 24-Bit-Startadresse MUST als Tabellenende gelten. Alle späteren Slots MUST ignoriert werden. Ungültige Einträge vor der Endmarke (ID > 6, LUN > 7, doppelt) werden wie bisher übersprungen.
- **FR-002**: Enthalten die Slots 0–55 kein $FF, MUST das Tabellenende als unbekannt gelten (Verhalten wie Feature 012), und Datenträger 0 MUST den Hinweis „Laufwerkstabelle ohne Endmarke“ (Kurztext mit „⚠“, ausführlich im Tooltip) tragen.
- **FR-003**: Bei bekanntem Tabellenende MUST der Bereich des Eintrags mit dem höchsten Start bis zum Tabellenende reichen (ersetzt für diesen Fall die Annahme aus 012, der letzte Eintrag habe kein Bereichsende).
- **FR-004**: Fehlt die Datei des letzten Eintrags und ist das Tabellenende bekannt, MUST ihre Zeile „Datei fehlt“ mit einem „Nicht vorhanden“-Balken bis zum Tabellenende zeigen (Änderung von 012 FR-007); reicht eine Partition weiter, MUST der Balken bis zu deren Ende reichen. „Datei fehlt – Größe unbekannt“ bleibt nur bei unbekanntem Tabellenende.
- **FR-005**: Dateien ohne Tabelleneintrag MUST frühestens am Tabellenende bzw. hinter dem am weitesten reichenden Datenträger angehängt werden (012 FR-006 bleibt sonst gültig).
- **FR-006**: Reicht eine Partition über das Tabellenende bzw. über das Ende des letzten Datenträgers hinaus, MUST dessen Balken bis zum Partitionsende reichen; der Teil jenseits des Tabellenendes MUST „Nicht vorhanden“ sein (Anpassung von 012 FR-010).

**Nicht gespeichert**

- **FR-007**: Ist eine vorhandene Datei mindestens 2 Blöcke kürzer als ihr Bereich laut Laufwerkstabelle, MUST der Rest bis zum Bereichsende als „Nicht gespeichert“ erscheinen. Das gilt für jeden Datenträger (ersetzt 012 FR-008 für vorhandene Dateien).
- **FR-008**: „Nicht vorhanden“ MUST nur noch für Bereiche fehlender Dateien und für Bereiche jenseits des Tabellenendes bzw. jenseits des Endes eines Datenträgers ohne Tabellenbereich gelten.
- **FR-009**: „Nicht gespeichert“-Bereiche ohne Partition MUST grau schraffiert, auswählbar (Einfachauswahl ohne Tabellenzeile) und mit Tooltip (Bezeichnung „Nicht gespeichert“, Erklärung, dass VICE mit fester Größe dort Nullen liest, Startposition, echte Größe in Blöcken und benutzerfreundlicher Einheit) gezeichnet werden.
- **FR-010**: Partitionsteile in einem „Nicht gespeichert“-Bereich MUST als Partition gezeichnet und grau schraffiert überlagert werden; ein Klick wählt die Partition; der Tooltip MUST den nicht gespeicherten Teil nennen; die Kennzeichnung „⚠ reicht über das Dateiende hinaus“ MUST bleiben. Partitionsteile in „Nicht vorhanden“ behalten die rote Überlagerung.
- **FR-011**: Die Legende MUST bei gültiger Partitionstabelle zusätzlich den Eintrag „Nicht gespeichert“ enthalten.

**Skalierung**

- **FR-012**: Würden die „Nicht gespeichert“-Blöcke ohne Partition einer Zeile zusammen mehr als 25 % der angezeigten Länge einnehmen, MUST ihre angezeigte Länge gemeinsam und im gleichen Verhältnis so verkürzt werden, dass sie genau 25 % der neuen angezeigten Länge ausmachen; jeder verkürzte Block MUST die Markierung „≈“ zeigen, und sein Tooltip MUST die echte Größe und „verkürzt dargestellt“ nennen. Besteht die Zeile nur aus „Nicht gespeichert“, MUST nicht verkürzt werden.
- **FR-013**: Alle anderen Blöcke (Partitionen, „Nicht zugeordnet“, „Nicht vorhanden“, Überlappung) MUST linear bleiben.
- **FR-014**: Die Balkenbreiten MUST proportional zur angezeigten Länge nach der Verkürzung, bezogen auf die längste Zeile, sein (ersetzt die Bezugsgröße aus 012 FR-015).

**1-Block-Lücke**

- **FR-015**: Ist eine vorhandene Datei genau 1 Block kürzer als ihr Bereich (bis zum nächsten Start oder bis zum Tabellenende), MUST dieser Block weder als „Nicht gespeichert“ noch als „Nicht vorhanden“ gezeichnet werden, er MUST nicht zur angezeigten Länge zählen, und es MUST kein Hinweis erscheinen – es sei denn, eine Partition liegt in diesem Block; dann wird ihr Teil normal gezeichnet (FR-010).
- **FR-016**: Eine um 1 Block zu lange Datei MUST weiterhin als „überlappt nächsten Datenträger“ gekennzeichnet werden.

**Allgemein**

- **FR-017**: Die 55-Geräte-Grenze MUST in keinem Text genannt werden; der Begriff bleibt „Laufwerkstabelle“.
- **FR-018**: Fehlerhafte Tabellenwerte MUST ohne Absturz behandelt werden; keine Datei wird verändert.

### Key Entities *(include if feature involves data)*

- **Laufwerkstabelle**: Liste der Einträge (SCSI-ID, LUN, Start) bis zur Endmarke plus Tabellenende (Startadresse der Endmarke) oder „Ende unbekannt“.
- **Datenträger**: wie in 012, mit Bereichsende auch für den letzten Eintrag bei bekanntem Tabellenende und dem neuen Hinweis „Laufwerkstabelle ohne Endmarke“ (nur Datenträger 0).
- **Nicht gespeicherter Bereich**: Bereich einer vorhandenen Datei laut Tabelle hinter ihrem Dateiende (ab 2 Blöcken); echte Länge und gegebenenfalls verkürzte Anzeigelänge.
- **Nicht vorhandener Bereich**: Bereich einer fehlenden Datei oder jenseits des Tabellenendes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `test_data/drive56.dhd` ohne LUN-Dateien zeigt in 100 % der Prüfungen 55 Zeilen; die letzte (ID 6 · LUN 6) hat einen „Nicht vorhanden“-Balken von genau 112640 Blöcken und keinen Text „Größe unbekannt“.
- **SC-002**: Mit `test_data/drive56/` beginnt `drive56.s67` in 100 % der Prüfungen bei Block 3160064, und keine Zeile enthält „Nicht gespeichert“.
- **SC-003**: Bei `test_data/empty_x64sc_.dhd` gibt es in 100 % der Prüfungen genau eine Zeile, deren Bereich bei 8388607 Blöcken endet; der „Nicht gespeichert“-Anteil nimmt 25 % (±1 Pixel) des Balkens ein und trägt „≈“; Partition 3 trägt „⚠“, und ihr Teil hinter Block 66590 ist grau überlagert.
- **SC-004**: In synthetischen Sets mit 1-Block-Abständen erscheint in 100 % der Prüfungen kein zusätzlicher Block und kein Hinweis; bei Abständen ab 2 Blöcken erscheint immer „Nicht gespeichert“.
- **SC-005**: Ein Benutzer kann in einer Zeile innerhalb von 5 Sekunden unterscheiden, ob ein Bereich fehlt (rot) oder nur nicht gespeichert ist (grau), und erkennt an „≈“, dass verkürzt dargestellt wird.
- **SC-006**: Das Öffnen der 56 Dateien von `drive56` dauert weiterhin höchstens 2 Sekunden.

## Assumptions

- Die Endmarke liegt laut Forum-Speicherkarte (Kap. 5) spätestens in Slot 55 ($0537); eine volle Tabelle hat ihre Endmarke dort (verifiziert mit `drive56.dhd`). Slot 55 wird nie als Gerät gelesen; steht dort kein $FF, gilt das Ende als unbekannt (Entscheidung der Session; die Rückfrage nannte irrtümlich „Slots 0–54“ – gemeint war der Fall ohne Endmarke).
- Verifiziert: In `drive56.dhd` ist die Startadresse der Endmarke (3160064) das Ende von ID 6 LUN 6; in `empty_x64sc_.dhd` liegt die Endmarke in Slot 1 mit 8388607.
- „Nicht gespeichert“ beschreibt das Verhalten von VICE mit fester Gerätegröße (Nullen hinter dem Dateiende); dieser Fall war in 012 Out of Scope und wird nun dargestellt, ohne die Dateien zu verändern.
- Die Hinweise aus 012 („nicht in Laufwerkstabelle“, „Datei fehlt“, „überlappt nächsten Datenträger“, „kein Vielfaches von 512 Byte“) bleiben unverändert.
- Automatische Tests erzeugen kleine synthetische Sets; Tests mit `test_data/drive56/` werden übersprungen, wenn der Ordner fehlt.

## Out of Scope

- Eigenständige Wechselmedien in LUN-Dateien (eigene System Area und Partitionstabelle)
- Anzeige von Standard-Geräteadresse, Standard-Partition und Swap ($05E1/$05E2/$05E4)
- Partitionsgröße mit 3 Byte ($1D–$1F)
- Hinweis bei Überschreitung des 24-Bit-Blockraums
- Vereinheitlichung der Begriffe „Laufwerkstabelle“/„Gerätetabelle“
- Jeder Hinweis auf die 55-Geräte-Grenze
- Ändern von Dateien oder der Laufwerkstabelle
