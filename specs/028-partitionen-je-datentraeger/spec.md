# Feature Specification: Lage der Partitionen je Datenträger prüfen

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-16

**Status**: Implemented

**Input**: User description: "Lage der Partitionen je Datenträger prüfen (Befunde aus Spec 025 und Spec 027, docs/OFFENE_PUNKTE.md Z. 88, 89, 90). Heute vergleicht die Warnung „reicht über das Ende der vorhandenen Dateien“ nur mit dem Ende der am weitesten hinten liegenden Datei (available_end_blocks in disk_set.py). Ziel: Prüfung je Datenträger mit einheitlichen Hinweisen für Partitionen, die ganz oder teilweise auf einem Bereich ohne passende Daten liegen: (1) hinter dem Ende einer gekürzten Datei in der Mitte der Laufwerkstabelle (Mutationskatalog luns_grenze-dhd-halbiert; Grafik schraffiert schon als „nicht gespeichert“, aber kein Hinweis), (2) auf einem fehlenden Datenträger in der Mitte (luns_grenze-s10-fehlt; heute meldet nur der Datenträger „Datei fehlt“, fehlt die hinterste Datei, kommt dagegen „reicht über …“), (3) auf einem Datenträger, der nicht in der Laufwerkstabelle steht, bzw. hinter dem Tabellenende (Szenario luns_entfernt, Spec 027 research.md R3: ZWEITE teilweise, D41 ganz auf dem nicht eingetragenen Bereich, D81 auf .s01 statt .s10; HD-DOS würde D41 hinter dem Ende der Platte suchen). Alles aus den Tabellen ableitbar, keine Partitionsinhalte lesen. Analyse-Log ist betroffen: neue Hinweise mit Stufe und Sprungziel, Glossarbegriffe, Abdeckungstest in tests/test_analysis_log.py, Nachbildungen in tools/vice_testdata/evaluate.py und analyse() mitziehen. Kein Feature-Branch (Feature Branch: nicht erstellt), Arbeit auf master. Klärungsfragen per AskUserQuestion."

Hintergrund: Spec 012/013 (Sätze aus mehreren Datenträgern, eigener Bereich je Datenträger, Laufwerkstabelle), Spec 015 („nicht genutzt“ hinter dem Ende laut Laufwerkstabelle), Spec 017 (Analyse-Log), Spec 025 (Mutationstests, Befunde N1 B1b und B2), Spec 027 (Szenario `luns_entfernt`, research.md R3) und die offenen Punkte „Partition reicht über das Ende ihrer Datei“ und „Partitionen auf fehlenden Datenträgern“ in `docs/OFFENE_PUNKTE.md`.

## Clarifications

### Session 2026-12-16

- Q: Wie sollen die Hinweise für betroffene Partitionen aussehen? → A: Ein Hinweis je Partition (nicht je Teilstück). Er nennt alle zutreffenden Gründe mit dem jeweiligen Datenträger und Block. Der Tooltip der Grafik zeigt dieselben Gründe.
- Q: Welche Stufe bekommt eine Partition auf einem Datenträger, der nicht in der Laufwerkstabelle steht, bzw. hinter deren Ende? → A: Stufe Hinweis, wie bei gekürzter oder fehlender Datei. HD-DOS erreicht den Bereich nicht, auch wenn die Datei Daten enthält.

## User Scenarios & Testing *(mandatory)*

Akteure: der **Nutzer** von CMD PartitionScout, der einen Satz aus DHD-Datei und LUN-Dateien öffnet und wissen will, welche Partitionen vollständig und für HD-DOS erreichbar gespeichert sind, und die **Testsuite**, die das an echten Abbildern und Mutationen prüft.

Begriffe: Jeder Datenträger hat laut Laufwerkstabelle einen **eigenen Bereich** im Blockraum der CMD HD. Eine Partition kann über mehrere Bereiche reichen. Ein Teil einer Partition ist **ohne passende Daten**, wenn er in einem der folgenden Bereiche liegt:

- **(a)** hinter dem Ende der Datei seines Datenträgers, aber noch in dessen Bereich („nicht gespeichert“),
- **(b)** auf einem Datenträger, dessen Datei fehlt,
- **(c)** auf einem Datenträger, der nicht in der Laufwerkstabelle steht, oder sonst hinter dem Ende der Laufwerkstabelle (für HD-DOS nicht erreichbar),
- **(d)** hinter dem Ende aller Dateien, ohne dass ein Datenträger den Bereich abdeckt.

### User Story 1 - Partition hinter dem Ende einer gekürzten Datei in der Mitte (Priority: P1)

Als Nutzer möchte ich einen Hinweis an jeder Partition, die ganz oder teilweise hinter dem Ende der Datei ihres Datenträgers liegt, auch wenn dieser Datenträger nicht der letzte ist. Heute schraffiert die Grafik den Teil als „nicht gespeichert“, ein Hinweis fehlt aber, weil nur mit dem Ende der hintersten Datei verglichen wird.

**Why this priority**: Das ist der allgemeinste Fall und die Grundlage für die Prüfung je Datenträger. Die bisherige Warnung „reicht über das Ende der vorhandenen Dateien“ geht darin auf.

**Independent Test**: Mutation `luns_grenze-dhd-halbiert` öffnen: Partition 1 (endet bei Block 8720, DHD-Datei hat nach dem Kürzen 4096 Blöcke) bekommt einen Hinweis, der den Datenträger und den Block nennt, ab dem die Daten fehlen. Im Analyse-Log steht er mit Stufe Hinweis und Sprung zur Partition.

**Acceptance Scenarios**:

1. **Given** `luns_grenze` mit halbierter DHD-Datei, **When** der Satz geöffnet wird, **Then** tragen alle Partitionen, die in den Bereich der DHD-Datei hinter Block 4096 hineinragen, je einen Hinweis „liegt ab Block … hinter dem Ende von luns_grenze.dhd“ (sinngemäß), im Analyse-Log mit Stufe Hinweis und Sprungziel, im Tooltip der Grafik mit demselben Grund.
2. **Given** das echte Abbild `hinter_dateiende` (eine einzelne Datei, Partitionen hinter ihrem Ende), **When** es geöffnet wird, **Then** tragen genau die Partitionen einen Hinweis, die heute „reicht über das Ende der vorhandenen Dateien hinaus“ melden, jetzt mit dem einheitlichen Text.
3. **Given** ein unverändertes echtes Abbild ohne gekürzte Dateien (z. B. `luns_grenze`, `viele_luns`, `alle_typen`), **When** es geöffnet wird, **Then** trägt keine Partition einen solchen Hinweis.

---

### User Story 2 - Partitionen auf einem fehlenden Datenträger (Priority: P1)

Als Nutzer möchte ich an jeder Partition, die ganz oder teilweise auf einem Datenträger liegt, dessen Datei fehlt, einen Hinweis bekommen, egal ob der Datenträger in der Mitte oder am Ende der Laufwerkstabelle steht. Heute meldet bei einem fehlenden Datenträger in der Mitte nur dieser selbst „Datei fehlt“, bei einem fehlenden letzten Datenträger dagegen die Partitionen „reicht über …“.

**Why this priority**: Die ungleiche Wirkung ist ein sichtbarer Widerspruch. Er wird mit derselben Prüfung je Datenträger behoben.

**Independent Test**: Mutation `luns_grenze-s10-fehlt` öffnen: Die Partitionen, die auf `.s10` liegen, bekommen je einen Hinweis „liegt (teilweise) auf dem fehlenden Datenträger luns_grenze.s10“. Bei `luns_grenze-s01-fehlt` nennen die betroffenen Partitionen entsprechend `.s01` statt „reicht über das Ende“.

**Acceptance Scenarios**:

1. **Given** `luns_grenze` ohne `.s10`, **When** der Satz geöffnet wird, **Then** trägt jede Partition mit einem Teil im Bereich von `.s10` genau einen Hinweis, der `.s10` als fehlenden Datenträger nennt. Der Datenträger behält seinen Fehler „Datei fehlt“.
2. **Given** `luns_grenze` ohne `.s01` (letzter Datenträger), **When** der Satz geöffnet wird, **Then** nennen die Hinweise der betroffenen Partitionen ebenfalls den fehlenden Datenträger und nicht mehr allgemein „reicht über das Ende der vorhandenen Dateien“.
3. **Given** eine Partition, die über einen vorhandenen und einen fehlenden Datenträger reicht, **When** der Satz geöffnet wird, **Then** nennt ihr Hinweis nur den fehlenden Datenträger als Grund.

---

### User Story 3 - Partitionen auf einem Datenträger außerhalb der Laufwerkstabelle (Priority: P2)

Als Nutzer möchte ich an jeder Partition, die ganz oder teilweise auf einem Datenträger liegt, der nicht in der Laufwerkstabelle steht, oder sonst hinter dem Ende der Laufwerkstabelle, einen Hinweis bekommen. HD-DOS erreicht diesen Teil nicht, auch wenn die Datei vorhanden ist.

**Why this priority**: Das ist der seltenere Fall: Ein Laufwerk wurde mit „add drive“ entfernt, oder eine LUN-Datei liegt ohne Eintrag daneben. Er baut auf der Prüfung aus Story 1 und 2 auf.

**Independent Test**: Echtes Abbild `luns_entfernt` öffnen (mit `.s10`): `ZWEITE` bekommt einen Hinweis „liegt ab Block … auf luns_entfernt.s10, der nicht in der Laufwerkstabelle steht“ (sinngemäß), `D41` ebenso (ganz). `D81` bekommt keinen Hinweis. Ohne `.s10` nennen `ZWEITE` und `D41` „hinter dem Ende der Laufwerkstabelle“ bzw. „ohne Datenträger“.

**Acceptance Scenarios**:

1. **Given** `luns_entfernt` mit `.s10`, **When** der Satz geöffnet wird, **Then** tragen `ZWEITE` und `D41` je einen Hinweis mit Stufe Hinweis, der den nicht eingetragenen Datenträger nennt. Die übrigen Partitionen tragen keinen.
2. **Given** `luns_entfernt` ohne `.s10`, **When** der Satz geöffnet wird, **Then** tragen `ZWEITE` und `D41` je einen Hinweis, dass sie hinter dem Ende der Laufwerkstabelle bzw. hinter dem Ende aller Dateien liegen. Die übrigen tragen keinen.
3. **Given** der letzte Datenträger ist in der Tabelle kürzer eingetragen, als seine Datei ist, und eine Partition liegt im „nicht genutzten“ Teil, **When** der Satz geöffnet wird, **Then** trägt diese Partition einen Hinweis „hinter dem Ende laut Laufwerkstabelle“. Der Hinweis steht jetzt auch im Analyse-Log, der Tooltip zeigt ihn heute schon.

---

### Edge Cases

- Eine Partition hat mehrere Gründe zugleich (z. B. zum Teil hinter einer gekürzten Datei und zum Teil auf einem fehlenden Datenträger): ein Hinweis, der alle Gründe in Blockreihenfolge nennt.
- Die Partition reicht über viele Datenträger, von denen mehrere fehlen: Es bleibt ein Hinweis. Mehrere fehlende Datenträger werden zusammengefasst genannt, ohne dass der Text unlesbar lang wird.
- Laufwerkstabelle ohne Endmarke: Das Ende des letzten Datenträgers ist unbekannt. Grund (c) „hinter dem Ende der Laufwerkstabelle“ entfällt dann, es gilt nur der Vergleich mit dem Dateiende.
- Ein toleriertes Block-Loch hinter einer Datei (Spec 013, ein Block ohne Partition) bleibt ohne Hinweis.
- Partitionen mit 0 Blöcken bekommen keinen Hinweis aus diesem Feature (eigener offener Punkt).
- Der letzte Block einer Datei ist angebrochen (kein Vielfaches von 512): Er zählt wie bisher als vorhanden.
- Fehlerhafte Partitionstabelle (keine Partitionen angezeigt): keine Partitionshinweise.
- DHD-Datei allein ohne Laufwerkstabelle bzw. ohne LUN-Dateien: Verhalten wie heute bei einer einzelnen Datei (nur Grund (a)/(d)).
- Überlappende Partitionen: Jede wird für sich geprüft. Der Überlappungshinweis bleibt unverändert.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Die Anwendung MUSS für jede angezeigte Partition prüfen, welche Teile ohne passende Daten liegen (Gründe (a)–(d)). Grundlage sind nur Laufwerkstabelle, Partitionstabelle und Dateigrößen, Partitionsinhalte werden nicht gelesen.
- **FR-002**: Die Prüfung MUSS je Datenträger erfolgen, nach demselben eigenen Bereich, den die Grafik verwendet. Ein Teil gilt genau dann als ohne passende Daten, wenn die Grafik ihn als nicht gespeichert, fehlend oder nicht genutzt zeigt (Gründe (a), (b), (d) und (c) hinter dem Tabellenende) oder wenn er auf einem Datenträger liegt, der nicht in der Laufwerkstabelle steht (Grund (c)). Für den letzten Fall MUSS die Grafik das Teilstück ebenfalls mit der gestrichelten roten Umrandung kennzeichnen. Heute zeigt sie es ohne Kennzeichnung.
- **FR-003**: Jede betroffene Partition MUSS genau einen Hinweis bekommen, der alle zutreffenden Gründe nennt, jeweils mit Datenträger (Dateiname) und dem Block, ab dem der Grund gilt.
- **FR-004**: Der Hinweis MUSS im Analyse-Log im Schritt „Partitionstabelle lesen“ (oder dem Schritt, in dem die Lage auf den Datenträgern bekannt ist) mit Stufe Hinweis und Sprungziel zur Partition stehen. Er ersetzt den bisherigen Eintrag „Sie reicht über das Ende der vorhandenen Dateien hinaus“.
- **FR-005**: Der Tooltip der Partition in der Grafik MUSS dieselben Gründe zeigen wie das Log. Die bisherigen allgemeinen Zeilen („⚠ Reicht über das Dateiende hinaus“, „⚠ Liegt hinter dem Ende laut Laufwerkstabelle“) werden durch die Gründe ersetzt oder um sie ergänzt. Die gestrichelte rote Umrandung bleibt genau für betroffene Partitionen.
- **FR-006**: Alle vier Gründe MÜSSEN dieselbe Stufe Hinweis haben (Clarifications). Der Fehler „Datei fehlt“ am Datenträger selbst bleibt unverändert.
- **FR-007**: Partitionen ohne Teile ohne passende Daten DÜRFEN keinen solchen Hinweis bekommen. Die unveränderten echten Abbilder MÜSSEN dieselben Hinweise behalten wie heute, abgesehen vom geänderten Text bei `hinter_dateiende`.
- **FR-008**: Neue Fachbegriffe (z. B. für die Gründe (c) und (d), falls nicht durch vorhandene Begriffe wie „nicht gespeichert“ und „nicht genutzt“ abgedeckt) MÜSSEN ins Glossar des Analyse-Logs.
- **FR-009**: Die Abdeckungsregel (`tests/log_coverage.py`) MUSS prüfen, dass jede in der Grafik als betroffen markierte Partition genau einen Hinweis im Log hat und umgekehrt.
- **FR-010**: Die Nachbildungen der Auswertung ohne Qt (`tools/vice_testdata/evaluate.py` und `analyse()` in `tests/test_analysis_log.py`) MÜSSEN mitgezogen werden, damit sie dieselben Hinweise liefern wie das Hauptfenster.
- **FR-011**: Die Tests MÜSSEN die Fälle aus den User Stories an echten Abbildern und Mutationen festhalten: `luns_grenze-dhd-halbiert`, `luns_grenze-s10-fehlt`, `luns_grenze-s01-fehlt`, `luns_entfernt` mit und ohne `.s10`, `hinter_dateiende`, und einen Fall „nicht genutzt“ auf dem letzten Datenträger. Katalogeinträge der Mutationstests, die heute mit `open_item` den alten Stand festhalten, MÜSSEN auf das neue Verhalten umgestellt werden.
- **FR-012**: Die Sollwerte der Testdaten (`expected.json`) und die Auswertung im Testdaten-Generator MÜSSEN konsistent bleiben. Ändern sich die Hinweise eines Szenarios (hier `luns_entfernt`), MÜSSEN die erwarteten Hinweise in Szenariodatei und `expected.json` gemeinsam angepasst werden, sodass ein Neubau `UNVERÄNDERT` meldet.
- **FR-013**: `docs/OFFENE_PUNKTE.md` MUSS aktualisiert werden: die Punkte „Partition reicht über das Ende ihrer Datei“ und „Partitionen auf fehlenden Datenträgern“ abhaken, mit Verweis auf diese Spec.

### Key Entities

- **Datenträger**: Datei eines Satzes (DHD oder LUN) mit Startblock, eigenem Bereich laut Laufwerkstabelle, Dateigröße und Status (vorhanden, fehlt, nicht in Laufwerkstabelle).
- **Partition**: Eintrag der Partitionstabelle mit Start und Größe im Blockraum. Sie wird in Teilstücke je Datenträger aufgeteilt.
- **Lagehinweis einer Partition**: Liste der Gründe (a)–(d), jeweils mit Datenträger und Startblock. Leer, wenn die Partition vollständig erreichbar gespeichert ist.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Bei allen in FR-011 genannten Sätzen trägt jede Partition, deren Teile die Grafik als nicht gespeichert, fehlend oder nicht genutzt zeigt, genau einen Hinweis, und keine andere Partition trägt einen (100 % Übereinstimmung zwischen Grafik und Log).
- **SC-002**: Bei allen unveränderten echten Abbildern außer `luns_entfernt` (zwei neue Hinweise für `ZWEITE` und `D41`) ändert sich die Zahl der Hinweise im Analyse-Log nicht. Die erwarteten Hinweise von `hinter_dateiende` (Teiltext „reicht über das Ende der“) bleiben gültig.
- **SC-003**: Ein fehlender Datenträger in der Mitte und am Ende der Laufwerkstabelle führt zu gleichartigen Hinweisen an den betroffenen Partitionen.
- **SC-004**: Jeder Hinweis nennt mindestens einen Dateinamen und einen Block, sodass der Nutzer die Stelle in der Grafik ohne weitere Rechnung findet.
- **SC-005**: Mutationstests (Katalog und systematischer Durchlauf) bleiben ohne Absturz und Hänger. Die Testsuite wird um höchstens 5 Sekunden langsamer.

## Assumptions

- Was „ohne passende Daten“ ist, entscheidet dieselbe Aufteilung, die die Grafik heute zeigt (eigener Bereich je Datenträger, Spec 013/015). Die Grafik ändert sich nur an zwei Stellen: Teilstücke auf einem Datenträger außerhalb der Laufwerkstabelle bekommen die gestrichelte Umrandung (FR-002), und der Tooltip nennt die Gründe (FR-005).
- Die Partitionstabelle bleibt maßgeblich: Betroffene Partitionen werden weiter übernommen und angezeigt, nur gekennzeichnet.
- Die Reihenfolge der Auswertung darf sich ändern, wenn die Prüfung die Lage der Datenträger braucht. `MainWindow._show_disk_set`, `evaluate.py` und `analyse()` werden dann gemeinsam angepasst (CLAUDE.md).
- Der Partitionsreiter (Tabelle) bekommt keine neue Spalte. Hinweise erscheinen wie bisher im Analyse-Log und in der Grafik.
- Spuren des Löschfehlers (Daten verschoben, Tabelle stimmig) sind nicht Teil dieses Features (eigener offener Punkt).
- Wortlaut der Hinweise legt der Plan fest. Er orientiert sich an den vorhandenen Texten der Datenträgerhinweise.
