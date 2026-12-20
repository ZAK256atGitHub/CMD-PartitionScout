# Feature Specification: Mutationstests auf Basis echter Abbilder

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-16

**Status**: Implemented

**Input**: User description: "Mutationstests auf Basis echter Abbilder: Die gescrubbten VICE-Abbilder unter test_data/real/ (Fixture real_image, z. B. leer, alle_typen, volle_tabelle, folgesektoren, luns_grenze, viele_luns) werden in den Tests gezielt beschädigt, z. B. Datei abgeschnitten (an verschiedenen Stellen: vor/in Signatur, Konfigurationsblock, Partitionstabelle, mitten in Partitionen), einzelne Bytes gekippt (Signatur, Laufwerkstabelle, Tabellenzeiger, Verkettung der Tabellensektoren, Typ-Byte, Start/Größe von Einträgen), Tabellenende bzw. Endmarke fehlt, LUN-Dateien fehlen oder sind zu kurz. Ziel: Die Auswertung (project_file, dhd_analysis, dev_block, disk_set, partition_table) stürzt bei keiner Mutation ab, liefert ein definiertes Ergebnis, und jede Abweichung erscheint im Analyse-Log (Spec 017, src/cmd_partitionscout/analysis_log.py) mit passender Stufe (Info/Hinweis/Fehler); der Abdeckungstest (jeder Hinweis der Ansichten steht auch im Log) soll auch für die mutierten Abbilder gelten. Mutationen werden nur in tmp_path erzeugt, nie in test_data/; nur Standardbibliothek, deterministisch (kein Zufall ohne festen Seed), Laufzeit der Testsuite soll moderat bleiben. Die Nachbildung der Auswertungsreihenfolge ohne Qt (analyse() in tests/test_analysis_log.py, tools/vice_testdata/evaluate.py) wird genutzt. Gefundene Fehler in der Auswertung werden als Bugfix behoben oder als offener Punkt in docs/OFFENE_PUNKTE.md eingetragen. Analyse-Log ist betroffen (Prüfung, ggf. fehlende Einträge ergänzen)."

Hintergrund: Spec 017 (Analyse-Log), Spec 021–024 (echte Abbilder aus dem Testdaten-Generator) und der offene Punkt „Mutationstests auf Basis echter Abbilder“ in `docs/OFFENE_PUNKTE.md`. Bisher prüfen die Tests Beschädigungen nur mit synthetischen Abbildern (`tests/lun_fixtures.py`), die unser eigenes Formatverständnis abbilden. Echte Abbilder enthalten Strukturen genau so, wie HD-DOS sie schreibt. Beschädigt man sie gezielt, lässt sich prüfen, wie robust die Auswertung bei realistischen Defekten ist.

## Clarifications

### Session 2026-12-16

- Q: Welche Befunde werden in diesem Feature behoben, welche nur als offener Punkt notiert? → A: Abstürze und Endlosschleifen immer beheben; fehlende oder falsch eingestufte Log-Einträge beheben, wenn die Änderung klein ist; größere Verhaltensänderungen (z. B. neue Anzeige) werden offene Punkte.
- Q: Wie groß ist der systematische Durchlauf (jedes Byte einzeln verändert)? → A: Ein Abbild mit Folgesektoren der Partitionstabelle (z. B. `folgesektoren`): jedes Byte des Konfigurationsblocks (512 Bytes, samt Laufwerkstabelle) und der ersten zwei Tabellensektoren (512 Bytes), je 2–3 feste Ersatzwerte, zusammen ca. 2.000–3.000 Auswertungen.
- Q: Werden die Beschädigungen auch im Hauptfenster geöffnet? → A: Der ganze Katalog läuft ohne Oberfläche; zusätzlich öffnet ein Test eine Stichprobe von ca. 5–8 Beschädigungen (je Art mindestens eine) im Hauptfenster und prüft, dass Tabellen, Grafik und Analyse-Reiter ohne Absturz aufgebaut werden.
- Q: Wie genau hält ein Katalogeintrag das erwartete Ergebnis fest? → A: Betroffener Schritt des Analyse-Logs, Ergebnis des Schritts (z. B. Status der Partitionstabelle, X, Anzahl der Laufwerke oder Partitionen), Stufe des Eintrags und ein Stichwort, das im Text des Eintrags vorkommen muss; nicht der vollständige Text.

## User Scenarios & Testing *(mandatory)*

Akteure: der **Entwickler**, der die Auswertung ändert und sich auf die Testsuite verlässt, und der **Nutzer** der Anwendung, der ein beschädigtes oder unvollständiges Abbild öffnet (z. B. abgebrochene Übertragung, fehlende LUN-Dateien, Bitfehler).

### User Story 1 - Beschädigte Abbilder führen nie zu einem Absturz (Priority: P1)

Als Nutzer möchte ich, dass die Anwendung ein beschädigtes Abbild öffnet, ohne abzustürzen oder hängen zu bleiben, und mir ein nachvollziehbares Ergebnis zeigt. Als Entwickler möchte ich das für eine feste Liste realistischer Beschädigungen an echten Abbildern automatisch geprüft haben.

**Why this priority**: Ein Absturz oder eine Endlosschleife beim Öffnen ist der schwerste Fehler, den die Anwendung haben kann. Gerade bei beschädigten Abbildern ist sie das Werkzeug, mit dem der Nutzer verstehen will, was los ist.

**Independent Test**: Die Testsuite erzeugt aus den eingecheckten Abbildern beschädigte Kopien und wertet jede mit der vollständigen Auswertungskette aus. Kein Fall endet mit einer unerwarteten Ausnahme oder läuft unbegrenzt.

**Acceptance Scenarios**:

1. **Given** ein echtes Abbild, das an einer bestimmten Stelle abgeschnitten wurde (vor der Signatur, mitten im Konfigurationsblock, mitten in der Partitionstabelle, mitten in einer Partition), **When** die Auswertung läuft, **Then** endet sie mit einem definierten Ergebnis (z. B. „keine Signatur“, „Tabelle unvollständig“, „Partition reicht über das Dateiende“) statt mit einer Ausnahme.
2. **Given** ein echtes Abbild mit einem gekippten Byte in einer ausgewerteten Struktur (Signatur, Laufwerkstabelle, Tabellenzeiger, Verkettung der Tabellensektoren, Typ-Byte, Start oder Größe eines Eintrags), **When** die Auswertung läuft, **Then** endet sie mit einem definierten Ergebnis.
3. **Given** ein Satz mit mehreren Laufwerken, bei dem LUN-Dateien fehlen, zu kurz oder zu lang sind, **When** die Auswertung läuft, **Then** endet sie mit einem definierten Ergebnis, und die betroffenen Laufwerke sind gekennzeichnet.
4. **Given** eine Verkettung der Tabellensektoren, die auf sich selbst oder einen früheren Sektor zeigt, **When** die Auswertung läuft, **Then** endet sie in begrenzter Zeit.

---

### User Story 2 - Jede Abweichung steht im Analyse-Log (Priority: P1)

Als Nutzer möchte ich im Reiter „Analyse“ nachlesen können, warum ein beschädigtes Abbild so angezeigt wird, wie es angezeigt wird. Jede Auffälligkeit, die die Ansichten zeigen, soll dort mit passender Stufe stehen.

**Why this priority**: Das Analyse-Log ist laut Spec 017 der Ort, an dem die Auswertung nachvollziehbar wird. Laufen Log und Ansichten bei beschädigten Abbildern auseinander, ist es gerade dann nutzlos, wenn es gebraucht wird.

**Independent Test**: Für jede Beschädigung prüft die Testsuite, dass das Log den betroffenen Schritt mit der erwarteten Stufe zeigt und dass jeder Hinweis der Ansichten (Laufwerke, Laufwerkstabelle, Partitionstabelle) auch im Log steht.

**Acceptance Scenarios**:

1. **Given** eine Beschädigung aus dem Katalog, **When** das Analyse-Log aufgebaut wird, **Then** enthält es im zuständigen Schritt einen Eintrag mit der im Katalog erwarteten Stufe (Info, Hinweis oder Fehler) und, wo die Auswertung abbricht, den Abbruch als Ergebnis des Schritts.
2. **Given** eine beliebige Beschädigung aus dem Katalog, **When** die Ansichten Hinweise zu Laufwerken, Slots der Laufwerkstabelle oder Partitionen zeigen würden, **Then** steht jeder dieser Hinweise auch im Analyse-Log (Abdeckungsregel wie im bestehenden Abdeckungstest).
3. **Given** das unbeschädigte Original, **When** das Log aufgebaut wird, **Then** enthält es keine Fehler, sodass jeder Fehler im beschädigten Abbild der Beschädigung zuzuordnen ist.

---

### User Story 3 - Gefundene Schwächen werden behoben oder festgehalten (Priority: P2)

Als Entwickler möchte ich, dass Schwächen, die die Mutationstests aufdecken (Absturz, fehlender Log-Eintrag, falsche Stufe, unplausibles Ergebnis), nicht stillschweigend als „erwartet“ in den Tests landen, sondern behoben oder als offener Punkt festgehalten werden.

**Why this priority**: Der Wert der Mutationstests liegt in den gefundenen Schwächen. Ohne Regel, was mit ihnen passiert, würden Tests den falschen Zustand festschreiben. Gegenüber dem Aufbau der Tests ist das aber nachgelagert.

**Independent Test**: Nach Abschluss gibt es zu jeder gefundenen Schwäche entweder eine Korrektur in der Auswertung samt Test oder einen Eintrag in `docs/OFFENE_PUNKTE.md`, auf den der zugehörige Test im Kommentar verweist.

**Acceptance Scenarios**:

1. **Given** eine Beschädigung führt zu einer Ausnahme in der Auswertung, **When** der Fehler behoben ist, **Then** liefert die Auswertung ein definiertes Ergebnis, das Analyse-Log beschreibt es, und der Mutationstest prüft dieses Ergebnis.
2. **Given** eine Schwäche wird bewusst nicht in diesem Feature behoben, **When** die Tests festgeschrieben werden, **Then** steht sie als offener Punkt in `docs/OFFENE_PUNKTE.md`, und der betroffene Test hält den heutigen Stand ausdrücklich als „heutiger Stand, siehe offener Punkt“ fest.

---

### Edge Cases

- Abschneiden genau an einer Sektor- oder Blockgrenze und ein Byte davor oder danach: Die Auswertung muss beide Fälle gleich sicher behandeln.
- Datei mit Länge 0 oder kürzer als die erste mögliche Signaturstelle.
- Gekipptes Byte in der Signatur: Die Signatursuche findet eine spätere oder gar keine Signatur. Ein früheres, zufällig passendes Muster darf nicht zu einem Absturz führen.
- Endmarke der Laufwerkstabelle fehlt oder steht zu früh; Laufwerkstabelle mit doppelten oder ungültigen ID/LUN-Einträgen; Startblöcke nicht aufsteigend.
- Verkettung der Tabellensektoren zeigt hinter das Dateiende, auf sich selbst, auf einen früheren Sektor oder auf einen ungültigen Track/Sektor.
- Typ-Byte eines Eintrags wird `00` (Rest wie bei einer gelöschten Partition) oder ein unbekannter Wert; Start oder Größe eines Eintrags werden so verändert, dass Partitionen überlappen, über das Dateiende oder über das Ende aller Laufwerke reichen.
- Zweite Systempartition oder Systempartition mit verändertem Start.
- Mehrere Laufwerke: LUN-Datei fehlt, ist kürzer als ihr Bereich, ist länger, ist kein Vielfaches von 512, oder eine zusätzliche LUN-Datei liegt im Ordner, die nicht in der Laufwerkstabelle steht.
- Große Sätze (`viele_luns`, ca. 1,6 GB entpackt, `gross` 256 MiB) dürfen nicht für jede Mutation neu kopiert werden, sonst wird die Testsuite zu langsam und belegt zu viel Platz.
- Die Abbilder sind gescrubbt: Bereiche außerhalb von Konfigurationsblock und Partitionstabelle sind im Systembereich genullt. Mutationen dort prüfen nichts Neues und gehören nicht in den Katalog.

## Requirements *(mandatory)*

### Functional Requirements

**Mutationen**

- **FR-001**: Die Testsuite MUSS beschädigte Abbilder aus den eingecheckten echten Abbildern erzeugen, ausschließlich als Kopien im temporären Testordner. Die eingecheckten Dateien unter `test_data/` DÜRFEN nie verändert werden.
- **FR-002**: Es MUSS einen festen, im Test lesbaren **Katalog der Beschädigungen** geben. Jede Beschädigung hat einen sprechenden Namen, das Ausgangsabbild, die Art der Veränderung, die Stelle (relativ zur gefundenen Struktur, nicht als feste Dateiposition, wo möglich) und das erwartete Ergebnis.
- **FR-003**: Der Katalog MUSS mindestens diese Arten abdecken:
  - **Abschneiden**: vor der Signatur, in der Signatur, im Konfigurationsblock, in der Laufwerkstabelle, im ersten Tabellensektor, in einem Folgesektor der Tabelle, mitten in einer Partition, jeweils auch an Block- bzw. Sektorgrenzen.
  - **Gekippte Bytes**: Signatur, Geräteadresse bzw. Felder des Konfigurationsblocks, Einträge der Laufwerkstabelle (ID/LUN, Startblock), Endmarke, Zeiger auf die Partitionstabelle, Verkettung der Tabellensektoren, Typ-Byte, Name, Start und Größe eines Partitionseintrags.
  - **Strukturfehler**: Endmarke fehlt; Verkettung bildet einen Zyklus oder zeigt hinter das Dateiende; überlappende Partitionen; Partition hinter dem Ende aller Laufwerke; zweite Systempartition.
  - **LUN-Dateien** (Sätze mit mehreren Laufwerken): fehlend, zu kurz, zu lang, Länge kein Vielfaches von 512, zusätzliche Datei ohne Eintrag in der Laufwerkstabelle.
- **FR-004**: Zusätzlich zum Katalog MUSS es einen **systematischen Durchlauf** geben: Für ein echtes Abbild mit Folgesektoren der Partitionstabelle wird jedes Byte des Konfigurationsblocks (512 Bytes, samt Laufwerkstabelle) und der ersten zwei Tabellensektoren (512 Bytes, samt Verkettung zum Folgesektor) einzeln durch 2–3 feste Ersatzwerte ersetzt (z. B. bitweise invertiert, `00`, `FF`), zusammen ca. 2.000–3.000 Auswertungen. Die Auswertung MUSS für jede Variante ohne Ausnahme und in begrenzter Zeit enden. Hier wird nur die Robustheit geprüft, nicht der genaue Log-Inhalt.
- **FR-005**: Alle Mutationen MÜSSEN deterministisch sein. Wo Werte gewählt werden, geschieht das mit fester Liste oder festem Startwert, sodass jeder Lauf dieselben Fälle prüft und ein Fehlschlag eindeutig reproduzierbar ist (der Name der Beschädigung bzw. die Byteposition steht in der Fehlermeldung).

**Erwartetes Verhalten der Auswertung**

- **FR-006**: Für jede Mutation MUSS die Auswertungskette (Öffnen, Signatursuche, Konfigurationsblock, Laufwerkstabelle, Partitionstabelle, Laufwerksanordnung, Aufteilung der Partitionen, Aufbau des Analyse-Logs) ohne unerwartete Ausnahme und in begrenzter Zeit enden. Es wird dieselbe Reihenfolge wie in der Anwendung verwendet (die Nachbildung ohne Oberfläche, wie in den bestehenden Log-Tests).
- **FR-007**: Für jede Beschädigung im Katalog MUSS der Test das erwartete Ergebnis prüfen: den betroffenen Schritt des Analyse-Logs, das Ergebnis dieses Schritts (z. B. Status der Partitionstabelle, gefundenes X, Anzahl der Laufwerke oder Partitionen), die Stufe des zugehörigen Eintrags (Info, Hinweis oder Fehler) und ein Stichwort, das im Text des Eintrags vorkommen muss (z. B. „Endmarke“). Der vollständige Text des Eintrags wird nicht verglichen, damit Umformulierungen im Log nicht viele Tests brechen.
- **FR-008**: Für jede Beschädigung im Katalog MUSS die **Abdeckungsregel** gelten: Jeder Hinweis, den die Ansichten zu Laufwerken, Slots der Laufwerkstabelle, Partitionen über dem Dateiende und überlappenden Partitionen zeigen würden, steht auch im Analyse-Log, mit derselben Stufe wie im bestehenden Abdeckungstest.
- **FR-009**: Für jedes verwendete Ausgangsabbild MUSS der Test zuerst bestätigen, dass das unbeschädigte Original keine Fehler im Analyse-Log hat. So ist jeder Fehler der Beschädigung zuzuordnen.

- **FR-009a**: Eine Stichprobe von ca. 5–8 Beschädigungen aus dem Katalog, mindestens eine je Art aus FR-003, MUSS zusätzlich im Hauptfenster geöffnet werden. Geprüft wird, dass Partitionstabelle, DevBlock-Ansicht, Laufwerks- und Partitionsgrafik und der Reiter „Analyse“ ohne Ausnahme aufgebaut werden und die Datei danach wieder geschlossen werden kann.

**Umgang mit Befunden**

- **FR-010**: Befunde der Mutationen werden so behandelt:
  - Ausnahmen und Endlosschleifen MÜSSEN in diesem Feature in der Auswertung behoben werden.
  - Fehlende oder falsch eingestufte Log-Einträge MÜSSEN in diesem Feature behoben werden, wenn die Änderung klein ist (nur Log-Aufbau, Glossar und Tests betroffen, keine neue Anzeige).
  - Größere Verhaltensänderungen (z. B. neue Anzeige, andere Auswertungslogik) und unplausible Ergebnisse, deren Korrektur das erfordert, MÜSSEN als offener Punkt in `docs/OFFENE_PUNKTE.md` eingetragen werden; der zugehörige Test verweist im Kommentar darauf.
  - Jede Korrektur folgt den Regeln in CLAUDE.md (Analyse-Log, Glossar, Tests).
- **FR-011**: Änderungen an der Auswertung infolge dieses Features MÜSSEN in allen Nachbildungen der Auswertungsreihenfolge mitgezogen werden (Testdaten-Generator, Log-Tests), wie in CLAUDE.md beschrieben.
- **FR-012**: Die Befunde MÜSSEN in der Recherche des Features zusammengefasst werden: welche Beschädigungen welche Schwächen gezeigt haben und wie sie gelöst oder eingetragen wurden.

**Rahmen**

- **FR-013**: Die Mutationstests MÜSSEN ohne VICE, ohne Netzwerk und nur mit den Mitteln laufen, die die Testsuite heute schon braucht.
- **FR-014**: Große Sätze MÜSSEN so verwendet werden, dass nicht für jede Mutation der ganze Satz kopiert wird (z. B. nur die DHD-Datei allein kopieren oder Beschädigungen mit LUN-Dateien auf einem kleinen Satz ausführen). Verknüpfungen im Dateisystem (Symlinks) werden nicht verwendet, weil sie unter Windows nicht zuverlässig sind.
- **FR-015**: `docs/OFFENE_PUNKTE.md` MUSS am Ende aktualisiert sein: der Punkt „Mutationstests auf Basis echter Abbilder“ abgehakt, neue offene Punkte aus FR-010 eingetragen.

### Key Entities

- **Beschädigung (Mutation)**: Name, Ausgangsabbild (Szenario), Art (abschneiden, Byte ändern, Strukturfehler, LUN-Datei), Stelle relativ zu einer Struktur, Ersatzwert oder neue Länge, erwartetes Ergebnis.
- **Erwartetes Ergebnis**: betroffener Schritt des Analyse-Logs, Ergebnis des Schritts (z. B. Status, X, Anzahl der Laufwerke oder Partitionen), erwartete Stufe des Log-Eintrags, Stichwort im Text des Eintrags, optional Verweis auf einen offenen Punkt.
- **Struktur**: benannter Bereich im echten Abbild, dessen Lage die Auswertung des Originals liefert (Signatur, Konfigurationsblock, Laufwerkstabelle, Tabellensektor n, Partitionseintrag n, Partition n, LUN-Datei).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Der Katalog umfasst mindestens 40 benannte Beschädigungen über mindestens 4 verschiedene Ausgangsabbilder, darunter mindestens ein Satz mit mehreren Laufwerken, und deckt alle in FR-003 genannten Arten ab.
- **SC-002**: Bei 100 % der Beschädigungen aus Katalog und systematischem Durchlauf endet die Auswertung ohne unerwartete Ausnahme und in begrenzter Zeit.
- **SC-003**: Bei 100 % der Beschädigungen aus dem Katalog steht jeder Hinweis der Ansichten auch im Analyse-Log, mit der erwarteten Stufe.
- **SC-004**: Die gesamte Testsuite wird durch dieses Feature um höchstens 15 Sekunden langsamer (heute ca. 19 s).
- **SC-005**: Jede gefundene Schwäche ist am Ende entweder behoben (mit Test) oder als offener Punkt eingetragen; es gibt keinen Test, der eine Ausnahme oder einen fehlenden Log-Eintrag stillschweigend als richtig festschreibt.
- **SC-006**: Nach jedem Testlauf sind die Dateien unter `test_data/` byte-gleich zum Stand vor dem Lauf.

## Assumptions

- Grundlage sind die 14 eingecheckten Szenarien unter `test_data/real/` und das Fixture `real_image` (samt `real_dhd_alone` und `real_set_copy`). Neue Abbilder mit VICE werden für dieses Feature nicht erzeugt.
- Die Mutationen betreffen nur Bereiche, die die Anwendung auswertet (Dateilänge, Signatur, Konfigurationsblock, Laufwerkstabelle, Partitionstabelle, Lage der Partitionen, LUN-Dateien). Inhalte der Partitionen liest die Anwendung nicht, Mutationen darin prüfen nichts.
- Geprüft wird die Auswertung ohne Oberfläche, in derselben Reihenfolge wie in der Anwendung. Die Oberfläche wird nur mit der Stichprobe aus FR-009a geprüft, und zwar nur auf Absturzfreiheit, nicht auf richtiges Zeichnen.
- „Begrenzte Zeit“ heißt: Jede einzelne Auswertung endet in höchstens 0,5 s (gemessen ca. 1 ms); ein Zeitlimit im Test fängt Endlosschleifen ab.
- Was als richtiges Ergebnis einer Beschädigung gilt, folgt dem heutigen Verhalten, soweit es plausibel und im Log beschrieben ist. Wo es das nicht ist, gilt FR-010.
- Analyse-Log: betroffen. Das Feature prüft das Log systematisch; Korrekturen der Auswertung ziehen Log, Glossar und Tests mit (CLAUDE.md, Spec 017).
- Gearbeitet wird direkt auf `master`, ohne Feature-Branch.
