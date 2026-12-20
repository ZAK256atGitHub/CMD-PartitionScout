# Feature Specification: Laufwerk entfernen im Testdaten-Generator

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-16

**Status**: Implemented

**Input**: User description: "Weiteres VICE-Szenario für den Testdaten-Generator (tools/vice_testdata/): Laufwerk entfernen mit „add drive“ v2.00 von der System-Disk (Antwort `r`). „add drive“ warnt, dass die Partitionstabelle dabei nicht angepasst wird; Partitionen auf dem entfernten und den folgenden Laufwerken werden ungültig (Spec 024, research.md R8). Ziel: echtes Abbild, an dem man sieht, was HD-DOS beim Entfernen in Laufwerkstabelle und Partitionstabelle hinterlässt, Sollwerte per $=P vom C64. Grundlage für die späteren Anwendungs-Features aus Spec 025 (N1 B2: Partitionen auf fehlenden Datenträgern; N1 B1b: Datei in der Mitte gekürzt). Prüfen, ob das Analyse-Log betroffen ist (Szenario selbst ändert die Auswertung nicht, aber Tests auf das Log mit dem neuen Abbild)."

Hintergrund: Spec 024 (mehrere Laufwerke, „add drive“, Szenarien `luns_grenze`, `luns_loeschen`, `luns_loeschfehler`), Spec 025 (Mutationstests, Befunde N1 B1b und B2), Spec 017 (Analyse-Log) und der offene Punkt „Laufwerk entfernen mit ‚add drive‘ (Antwort `r`)“ in `docs/OFFENE_PUNKTE.md`.

## Clarifications

### Session 2026-12-16

Vorversuch (research.md R1–R3): „add drive“ entfernt jedes Zusatzlaufwerk, das man per Cursor wählt, nur das Systemlaufwerk nicht. Die folgenden Laufwerke rücken samt Startblöcken nach, die Partitionstabelle bleibt byte-gleich. HD-DOS listet danach alle Partitionen, mit und ohne die Datei des entfernten Laufwerks.

- Q: Welche Szenarien sollen eingecheckt werden? → A: Eines, `luns_entfernt`: Aufbau wie `luns_grenze`, danach ID 1/LUN 0 entfernen; die Datei `.s10` wird mit eingecheckt. Den Fall ohne `.s10` prüfen die Tests mit einer Kopie des Satzes ohne diese Datei. Ein Schlüssel zum Weglassen der Datei (FR-004) entfällt damit.

## User Scenarios & Testing *(mandatory)*

Akteure: der **Entwickler**, der mit dem Testdaten-Generator Abbilder erzeugt und eincheckt, die **Testsuite**, die die eingecheckten Abbilder ohne VICE prüft, und mittelbar der **Nutzer** von CMD PartitionScout, der einen Satz öffnet, aus dem ein Laufwerk entfernt wurde.

### User Story 1 - Klären, was „add drive“ beim Entfernen tut (Priority: P1)

Als Entwickler möchte ich zuerst wissen, was „add drive“ beim Entfernen eines Laufwerks genau macht: Welche Fragen stellt es? Welches Laufwerk entfernt es (wählbar oder immer das letzte)? Was steht danach in der Laufwerkstabelle: Rücken die folgenden Laufwerke nach, und ändern sich ihre Startblöcke? Bleibt die Partitionstabelle wirklich unverändert? Was listet `$=P` danach, und antwortet die HD überhaupt noch? Wie verhält sich VICE, wenn die Datei des entfernten Laufwerks weiter neben der DHD-Datei liegt oder fehlt?

**Why this priority**: Davon hängt ab, wie das Szenario aussieht, welche Sollwerte es hat und welche Hinweise die Anwendung zeigen sollte. Ohne diese Antworten lassen sich weder Szenariodatei noch Erwartungen festlegen.

**Independent Test**: Der Vorversuch ist in der Recherche des Features dokumentiert: Bildschirmabfolge von „add drive“ mit `R`, Laufwerkstabelle vorher und nachher (Bytes bei `X·512 + $500`), Partitionstabelle vorher und nachher, Liste `$=P` nach dem Neustart und die Auswertung der Anwendung für das Ergebnis.

**Acceptance Scenarios**:

1. **Given** ein Satz wie `luns_grenze` (drei Laufwerke, Partitionen auch über Laufwerksgrenzen), **When** der Entwickler im Konfigurationsmodus „add drive“ startet und `R` wählt, **Then** ist festgehalten, welche Fragen kommen, welches Laufwerk entfernt werden kann und was „add drive“ dabei anzeigt (auch die Warnung zur Partitionstabelle).
2. **Given** das Ergebnis aus Szenario 1, **When** Laufwerkstabelle und Partitionstabelle vorher und nachher verglichen werden, **Then** ist festgehalten, welche Bytes sich geändert haben (Plätze, Startblöcke, Endmarke) und ob die Partitionstabelle byte-gleich geblieben ist.
3. **Given** das Ergebnis aus Szenario 1, **When** VICE neu startet (einmal mit, einmal ohne die Datei des entfernten Laufwerks) und `$=P` gelistet wird, **Then** ist festgehalten, ob die HD antwortet, welche Partitionen HD-DOS listet und wie die Anwendung denselben Satz auswertet.

---

### User Story 2 - Szenario mit entferntem Laufwerk (Priority: P1)

Als Entwickler möchte ich in einer Szenariodatei angeben, dass nach dem Anlegen der Partitionen ein Laufwerk wieder entfernt wird, und daraus mit einem Befehl ein Abbild erzeugen, das wie die bisherigen Szenarien gescrubbt mit Sollwerten eingecheckt wird.

**Why this priority**: Nur ein eingechecktes echtes Abbild prüft dauerhaft und ohne VICE, wie die Anwendung einen solchen Satz auswertet, und liefert die Grundlage für die späteren Hinweise zu Partitionen auf fehlenden oder ausgetragenen Datenträgern.

**Independent Test**: `build <szenario>` aufrufen. Danach liegen DHD-Datei, LUN-Dateien, Sollwerte und Manifesteintrag unter `test_data/real/`, und `pytest` prüft sie ohne VICE.

**Acceptance Scenarios**:

1. **Given** eine Szenariodatei mit Laufwerken, Partitionen und einem Schritt „Laufwerk entfernen“, **When** der Entwickler den Bau aufruft, **Then** trägt das Werkzeug die Laufwerke ein, legt die Partitionen an, entfernt das angegebene Laufwerk mit „add drive“, liest danach die angezeigte Laufwerkstabelle und `$=P` als Sollwerte und legt das Ergebnis gescrubbt und komprimiert ab.
2. **Given** die Laufwerkstabelle, die „add drive“ nach dem Entfernen anzeigt, **When** sie nicht der Erwartung aus der Szenariodatei entspricht, **Then** legt das Werkzeug nichts ab und meldet die Abweichung (wie bei Spec 024).
3. **Given** bestehende Szenarien (mit und ohne Laufwerke), **When** sie nach diesem Feature erneut erzeugt werden, **Then** bleiben sie byte-gleich (`UNVERÄNDERT`), samt Manifesteintrag und Sollwerten.
4. **Given** eine Szenariodatei mit fehlerhafter Angabe zum Entfernen (z. B. Laufwerk nicht in der Tabelle, ID 0/LUN 0, Entfernen ohne Laufwerke), **When** sie geladen wird, **Then** meldet das Werkzeug Datei, Feld und Grund, bevor VICE startet.

---

### User Story 3 - Anwendung wertet den Satz aus, Tests halten das Verhalten fest (Priority: P2)

Als Nutzer von CMD PartitionScout möchte ich einen Satz öffnen können, aus dem ein Laufwerk entfernt wurde, ohne Absturz und mit einer Auswertung, die zeigt, was in den Tabellen steht. Als Entwickler möchte ich, dass die Testsuite das heutige Verhalten der Anwendung an diesem echten Abbild festhält (Laufwerke, Partitionen, Hinweise, Analyse-Log), damit die späteren Features zu B1b und B2 einen echten Ausgangspunkt haben.

**Why this priority**: Das Szenario selbst ändert die Auswertung nicht. Der Wert liegt darin, das heutige Verhalten an echten Daten zu prüfen und Lücken als offene Punkte zu benennen; neue Hinweise in der Anwendung sind eigene Features.

**Independent Test**: Die Testsuite wertet das neue Abbild aus und vergleicht Laufwerke und Partitionen mit den Sollwerten; das Analyse-Log enthält keinen Absturz, und jeder Hinweis der Ansichten steht auch im Log (Abdeckungstest).

**Acceptance Scenarios**:

1. **Given** das eingecheckte Abbild, **When** die Anwendung es auswertet, **Then** stimmt ihre Laufwerksliste mit der Laufwerkstabelle aus „add drive“ überein, und ihre Partitionsliste mit `$=P` (oder, falls HD-DOS keine Liste liefert, mit der Partitionstabelle laut Vorversuch).
2. **Given** dasselbe Abbild, **When** das Analyse-Log aufgebaut wird, **Then** enthält es genau die im Szenario als erwartet eingetragenen Hinweise, keine Fehler außer den erwarteten, und jeder Hinweis der Ansichten steht auch im Log.
3. **Given** das Ergebnis zeigt, dass Partitionen ohne Hinweis auf einem ausgetragenen oder fehlenden Laufwerk liegen, **When** das festgestellt ist, **Then** steht das als Befund in der Recherche und wird den offenen Punkten B1b/B2 in `docs/OFFENE_PUNKTE.md` zugeordnet, ohne die Anwendung in diesem Feature zu ändern.

---

### Edge Cases

- „add drive“ entfernt nur das letzte Laufwerk der Tabelle oder lässt kein bestimmtes wählen. Dann bestimmt das die möglichen Szenarien; das Schema lässt nur zu, was der Vorversuch zeigt.
- ID 0/LUN 0 (das Laufwerk mit dem System) soll entfernt werden. „add drive“ lehnt das vermutlich ab; das Schema lehnt es auf jeden Fall vorher ab.
- Nach dem Entfernen rücken die folgenden Laufwerke in der Tabelle nach und bekommen neue Startblöcke. Dann liegen Partitionen der folgenden Laufwerke an anderen Stellen als vorher; das ist genau der Fall, den „add drive“ ankündigt.
- Die Datei des entfernten Laufwerks liegt weiter neben der DHD-Datei. VICE meldet das Laufwerk dann am SCSI-Bus, und die Anwendung zeigt die Datei als „nicht in Laufwerkstabelle“. Laut Klärung bleibt die Datei im eingecheckten Satz; den Fall ohne die Datei decken die Tests mit einer Kopie des Satzes ab (FR-004).
- Nach dem Entfernen antwortet die HD nicht mehr oder `$=P` hängt. Laut Vorversuch tritt das nicht ein: Die HD meldet sich normal, und `$=P` listet alle Partitionen (research.md R2).
- Partitionen reichen nach dem Entfernen über das Ende der letzten eingetragenen Datei hinaus. Die Anwendung meldet das heute schon als Hinweis „reicht über das Ende der vorhandenen Dateien“; das Szenario trägt ihn dann als erwarteten Hinweis ein.
- Der Klick in den Konfigurationsmodus geht ins Leere; die vorhandene Wiederholung greift auch hier.

## Requirements *(mandatory)*

### Functional Requirements

**Vorversuch**

- **FR-001**: Vor jeder Änderung am Werkzeug MUSS ein Vorversuch in VICE 3.9 klären und dokumentieren: Ablauf von „add drive“ mit `R` (Fragen, Auswahl des Laufwerks, Warnungen), Laufwerkstabelle und Partitionstabelle vorher und nachher, Verhalten der HD und `$=P` nach dem Neustart mit und ohne die Datei des entfernten Laufwerks, und die Auswertung der Anwendung für das Ergebnis.
- **FR-002**: Das Ergebnis MUSS in der Recherche des Features stehen und festlegen, welche Szenarien gebaut werden (z. B. mittleres oder letztes Laufwerk entfernen, Datei behalten oder weglassen).

**Szenarien**

- **FR-003**: Eine Szenariodatei MUSS einen Schritt „Laufwerk entfernen“ beschreiben können, der nach dem Anlegen bzw. Löschen von Partitionen das angegebene Laufwerk (ID/LUN) mit „add drive“ austrägt, in einem eigenen Durchgang mit frischem VICE im Konfigurationsmodus wie beim Eintragen.
- **FR-004**: Die Datei des entfernten Laufwerks MUSS im abgelegten Satz bleiben (Clarifications). Den Fall ohne die Datei MÜSSEN die Tests mit einer Kopie des Satzes ohne diese Datei abdecken.
- **FR-005**: Nach dem letzten Durchgang MUSS das Werkzeug die von „add drive“ angezeigte Laufwerkstabelle als Sollwert festhalten und mit der Erwartung aus der Szenariodatei vergleichen; bei Abweichung legt es nichts ab.
- **FR-006**: Die Sollwerte `$=P` und Laufwerksstatus MÜSSEN wie bisher vom fertigen Satz abgeholt werden. Liefert HD-DOS keine Liste, halten die Sollwerte genau das fest.
- **FR-007**: Beim Laden MUSS das Werkzeug den Schritt prüfen (Laufwerk steht im Szenario und ist eingetragen, nicht ID 0/LUN 0, nur in Szenarien mit Laufwerken, nur was laut Vorversuch möglich ist) und Fehler mit Datei, Feld und Grund melden, bevor VICE startet.
- **FR-008**: Bestehende Szenarien MÜSSEN gültig bleiben und unverändert erzeugt werden (`UNVERÄNDERT`); bisherige `expected.json` und Manifesteinträge bleiben byte-gleich.
- **FR-009**: Mindestens ein neues Szenario MUSS ein Laufwerk aus der Mitte der Laufwerkstabelle entfernen, auf dem oder hinter dem Partitionen liegen (Grundlage für B2), sofern „add drive“ das zulässt; sonst das letzte Laufwerk mit Partitionen darauf.
- **FR-010**: Scrubben, Manifest und Entpacken MÜSSEN wie bei Spec 024 auch für den neuen Satz funktionieren (DHD-Datei bis auf die Strukturen genullt, LUN-Dateien vollständig genullt, Auswertung vor und nach dem Scrubben gleich).

**Anwendung und Analyse-Log**

- **FR-011**: Die Auswertung der Anwendung wird in diesem Feature nicht geändert. Das Analyse-Log ist nur über Tests betroffen: Die vorhandenen Log-Tests MÜSSEN mit dem neuen Abbild laufen (Abdeckungstest: jeder Hinweis der Ansichten steht im Log), und ein neuer Test MUSS die Log-Einträge zu Laufwerken und zu den betroffenen Partitionen für dieses Abbild prüfen.
- **FR-012**: Zeigt sich beim Auswerten ein Absturz oder ein falscher Wert der Anwendung, MUSS er als eigener Bugfix behandelt werden und das Analyse-Log nach CLAUDE.md mitziehen. Fehlende Hinweise (Partitionen auf ausgetragenen oder fehlenden Laufwerken) sind keine Bugfixes, sondern werden den offenen Punkten B1b/B2 zugeordnet.

**Tests und Dokumentation**

- **FR-013**: Die Testsuite MUSS für das neue Abbild prüfen: Laufwerksliste wie die Tabelle aus „add drive“, Partitionsliste wie `$=P`, erwartete Hinweise, keine unerwarteten Fehler.
- **FR-014**: Die README des Werkzeugs MUSS den neuen Schritt und die neuen Szenarien beschreiben. `docs/OFFENE_PUNKTE.md` MUSS aktualisiert werden: Punkt „Laufwerk entfernen“ abhaken, Befunde des Vorversuchs eintragen und die Punkte B1b/B2 um das neue Abbild als Testgrundlage ergänzen.

### Key Entities

- **Szenario**: wie bisher, neu mit einem Schritt „Laufwerk entfernen“ (ID, LUN); die Datei des entfernten Laufwerks bleibt im Satz.
- **Laufwerkstabelle**: Plätze mit ID/LUN und Startblöcken, Endmarke; ändert sich beim Entfernen.
- **Partitionstabelle**: bleibt laut Warnung von „add drive“ unverändert; ihre Starts beziehen sich danach womöglich auf andere Laufwerke.
- **Sollwerte**: Laufwerkstabelle nach dem Entfernen (`c64.drives`), Liste `$=P`, Laufwerksstatus, Werte aus dem Szenario.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Der Vorversuch ist abgeschlossen und dokumentiert, bevor Code am Werkzeug geändert wird.
- **SC-002**: Jedes neue Szenario lässt sich mit einem einzigen Befehl ohne weitere Eingaben erzeugen; ein zweiter Lauf meldet `UNVERÄNDERT`.
- **SC-003**: Die bisherigen 17 eingecheckten Szenarien bleiben unverändert; `luns_grenze` meldet beim Neubau `UNVERÄNDERT`.
- **SC-004**: Für das neue Abbild stimmen Laufwerke und Partitionen der Anwendung zu 100 % mit den Sollwerten überein, und der Abdeckungstest des Analyse-Logs ist grün.
- **SC-005**: Die eingecheckten Dateien eines neuen Szenarios sind zusammen höchstens 1 MiB groß.
- **SC-006**: Die Testsuite wird durch die neuen Abbilder um höchstens 5 Sekunden langsamer.
- **SC-007**: Der offene Punkt „Laufwerk entfernen“ ist abgehakt, und die Punkte B1b/B2 nennen das neue Abbild als Testgrundlage oder halten fest, warum es dafür nicht taugt.

## Assumptions

- VICE 3.9, ROMs, HD-System-Disk mit „add drive“ v2.00 und der Patch von HD-Tools sind wie für Spec 021–026 eingerichtet.
- Das neue Szenario baut auf dem Aufbau von `luns_grenze` auf (kleine Platte, wenige Laufwerke, Partitionen über Grenzen), damit der Bau in etwa einer Minute läuft; `viele_luns` wird nicht verändert.
- Die Anwendung liest keine Partitionsinhalte; geprüft werden nur Signatur, Konfigurationsblock, Laufwerkstabelle und Partitionstabelle.
- Neue Hinweise in der Anwendung (Partitionen auf ausgetragenen oder fehlenden Laufwerken, Prüfung je Datenträger) gehören nicht zu diesem Feature, sondern zu den offenen Punkten B1b/B2.
- Mehrere Installationen (Spec 026) werden mit dem Entfernen nicht kombiniert.
