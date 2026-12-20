# Feature Specification: Plattengrößen, Startversatz und Reste in Folgesektoren im Testdaten-Generator

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-16

**Status**: Implemented

**Input**: User description: "VICE-Testdaten-Generator (tools/vice_testdata/), weitere Szenarien mit den vorhandenen Bausteinen: (1) verschiedene Plattengrößen (image_size bzw. disk_size_bytes/-drive8fixedsize, z. B. sehr klein, 32 MiB, groß) mit Tests für Laufwerkstabelle und Aufteilung; (2) Startversatz X: neues Szenario-Feld für den Startblock, den create sys beim Installieren abfragt (bisher immer Vorgabe 384); zulässige Werte klären, Signatursuche, Scrub und Erlaubnisliste müssen mit dem Versatz rechnen; (3) Reste gelöschter Partitionen in Folgesektoren der Partitionstabelle (Nummern ≥ 8) über [[step]] anlegen/löschen, mit Tests für die Zählung der leeren Einträge im Analyse-Log. Keine neue HD-Tools-Bedienung. Analyse-Log: Auswertung unverändert, nur Tests betroffen – ausdrücklich prüfen. Feature Branch: nicht erstellt (direkt auf master). Nicht enthalten: mehrere LUNs/IDs und Löschfehler (eigene Spec 024), Laufzeit von volle_tabelle (Refactoring)."

Hintergrund: Spec 021 (`specs/021-vice-testdaten-generator/`), Spec 022 (`specs/022-vice-geloeschte-partitionen/`) und die offenen Punkte „Weitere VICE-Szenarien für den Testdaten-Generator“ und „Weiteres VICE-Szenario: Reste über mehrere Sektoren der Partitionstabelle verteilt“ in `docs/OFFENE_PUNKTE.md`.

## Clarifications

### Session 2026-12-16

- Q: Wie groß soll die „große“ Platte mindestens sein? → A: 256 MiB.

## User Scenarios & Testing *(mandatory)*

Akteure: der **Entwickler**, der mit dem Testdaten-Generator Abbilder erzeugt und eincheckt, und die **Testsuite**, die die eingecheckten Abbilder verwendet (lokal und in CI, ohne VICE).

### User Story 1 - Abbilder mit verschiedenen Plattengrößen (Priority: P1)

Als Entwickler möchte ich echte Abbilder mit deutlich verschiedenen Plattengrößen erzeugen: eine sehr kleine Platte, die übliche Größe von 32 MiB und eine große Platte. Bisher sind fast alle echten Abbilder 32 MiB groß. Ob die Anwendung die Laufwerkstabelle und die Aufteilung des Plattenbereichs bei anderen Größen richtig auswertet, ist nur mit synthetischen Daten geprüft.

**Why this priority**: Die Plattengröße bestimmt die Laufwerkstabelle, das Ende des verfügbaren Bereichs und die Aufteilung der Partitionen. Diese Werte zeigt die Anwendung in jeder Ansicht.

**Independent Test**: `build <szenario>` für jedes neue Größen-Szenario aufrufen. Danach liegen Abbild, Sollwerte und Manifesteintrag unter `test_data/real/`, und `pytest` prüft sie ohne VICE.

**Acceptance Scenarios**:

1. **Given** eine Szenariodatei nennt eine Plattengröße, **When** der Entwickler `build <szenario>` aufruft, **Then** installiert das Werkzeug HD-DOS auf einer Platte dieser Größe, legt die Partitionen des Szenarios an und legt das Ergebnis wie bisher gescrubbt ab.
2. **Given** das eingecheckte Abbild einer sehr kleinen Platte, **When** die Anwendung es auswertet, **Then** entsprechen Laufwerkstabelle, Ende des verfügbaren Bereichs und Aufteilung der Partitionen der Plattengröße, und die Partitionsliste stimmt mit der Liste `$=P` des C64 überein.
3. **Given** das eingecheckte Abbild einer großen Platte, **When** die Anwendung es auswertet, **Then** gilt dasselbe, und Partitionen weit hinten auf der Platte werden an ihrer richtigen Stelle gezeigt.
4. **Given** eine Szenariodatei nennt eine Plattengröße, die zu klein ist für den Startblock und die 2048 Blöcke dahinter, die `create sys` verlangt, **When** das Szenario geladen wird, **Then** bricht das Werkzeug mit einer verständlichen Meldung ab, bevor VICE startet, und die bisherigen Dateien des Szenarios bleiben unverändert. Eine Obergrenze prüft das Werkzeug nicht. Größen über 256 MiB sind in diesem Feature nicht vorgesehen.

---

### User Story 2 - Abbilder mit anderem Startversatz X (Priority: P1)

Als Entwickler möchte ich in einer Szenariodatei festlegen, an welchem Startblock `create sys` das System anlegt. Bisher bestätigt das Werkzeug immer die Vorgabe 384, daher liegt die Signatur in allen echten Abbildern bei X = 384. Die Signatursuche der Anwendung probiert aber X in Schritten von 128 durch, und diese Suche ist an echten Abbildern nur für einen einzigen Wert geprüft.

**Why this priority**: Wenn die Signatur an der falschen Stelle gesucht oder gefunden wird, ist die ganze weitere Auswertung falsch.

**Independent Test**: `build <szenario>` für ein Szenario mit einem anderen Startblock aufrufen und danach `pytest` ausführen. Die Anwendung findet die Signatur bei dem Startblock aus dem Szenario.

**Acceptance Scenarios**:

1. **Given** eine Szenariodatei nennt einen Startblock, **When** das Werkzeug HD-DOS installiert, **Then** gibt es bei `create sys` diesen Startblock an statt die Vorgabe zu bestätigen. Nach dem Neustart meldet sich das Laufwerk wie bisher mit `73, CMD HD DOS V1.92`.
2. **Given** eine Szenariodatei nennt keinen Startblock, **When** das Werkzeug HD-DOS installiert, **Then** bestätigt es wie bisher die Vorgabe 384. Die vorhandenen Szenarien bleiben byte-gleich (`UNVERÄNDERT`).
3. **Given** das eingecheckte Abbild mit anderem Startblock, **When** die Anwendung es auswertet, **Then** findet sie die Signatur genau bei diesem X. Konfigurationsblock, Laufwerkstabelle und Partitionstabelle werden relativ zu diesem X gelesen, und die Partitionsliste stimmt mit der Liste `$=P` überein.
4. **Given** ein Abbild mit anderem Startblock, **When** das Werkzeug es scrubbt, **Then** bleiben genau Konfigurationsblock und Partitionstabelle an ihrer Lage relativ zu diesem X erhalten, und die Auswertung vor und nach dem Scrubben ist gleich.
5. **Given** eine Szenariodatei nennt einen Startblock, den `create sys` nicht annimmt, **When** das Szenario geladen wird, **Then** meldet das Werkzeug den Fehler in der Szenariodatei, bevor VICE startet.

---

### User Story 3 - Reste in Folgesektoren der Partitionstabelle (Priority: P2)

Als Entwickler möchte ich ein Abbild, in dem Reste gelöschter Partitionen nicht nur im ersten Sektor der Partitionstabelle stehen, sondern auch in Folgesektoren (Nummern ≥ 8). Das Analyse-Log zählt die leeren Einträge je Sektor. Bisher ist diese Zählung an echten Abbildern nur für den ersten Sektor geprüft.

**Why this priority**: Die Zählung ist nur ein Teil des Analyse-Logs, und das Szenario braucht nur Bausteine, die es seit Spec 022 schon gibt.

**Independent Test**: `build <szenario>` aufrufen und danach `pytest` ausführen. Die Tests prüfen die Zahl der leeren Einträge in jedem betroffenen Sektor.

**Acceptance Scenarios**:

1. **Given** ein Szenario legt Partitionen mit Nummern in mindestens zwei Folgesektoren an und löscht dort einzelne wieder, **When** das Werkzeug es erzeugt, **Then** enthält das Abbild Reste mit Typ `00` in diesen Folgesektoren.
2. **Given** das eingecheckte Abbild, **When** das Analyse-Log aufgebaut wird, **Then** stimmt die Zahl der übersprungenen leeren Einträge in jedem Sektor mit der Zahl überein, die sich aus den Schritten des Szenarios ergibt, Reste eingeschlossen.
3. **Given** dasselbe Abbild, **When** die Anwendung es auswertet, **Then** stimmt die Partitionsliste mit der Liste `$=P` überein, und es gibt keine Überlappungen und keine Fehler im Analyse-Log.

---

### Edge Cases

- Sehr kleine Platte: Der Platz reicht nach dem System nur für wenige Partitionen. Das Szenario darf nur Partitionen anlegen, die HD-Tools auf dieser Platte annimmt. Lehnt HD-Tools eine Partition wegen Platzmangels ab, ist das ein Fehler des Szenarios, kein stilles Weglassen.
- Große Platte: Rohes Abbild, Arbeitsordner und Entpacken in den Tests werden entsprechend groß. Die eingecheckte, gescrubbte und komprimierte Datei muss trotzdem klein bleiben.
- Startblock 0: Das System beginnt am Anfang der Datei. Die Signatursuche muss den ersten Kandidaten X = 0 treffen und darf nicht erst bei einem späteren X fündig werden.
- Startblock größer als die Vorgabe: Vor dem System liegt ein Bereich, den `create sys` auf Wunsch löscht („clear area below system?“). Der Bereich gehört nicht zur Erlaubnisliste des Scrubbens.
- Startblock, der kein Vielfaches von 128 ist: `create sys` kann ihn nicht erzeugen, weil es den Startblock nur in Schritten von 128 einstellt (research.md R1). Die Szenariodatei lehnt solche Werte ab.
- Startblock so groß, dass das System nicht mehr auf die Platte passt: Fehler der Szenariodatei, möglichst vor dem Start von VICE.
- Folgesektoren: Ein Sektor ohne belegte Einträge, der nur Reste enthält, muss genauso gezählt werden wie ein gemischter Sektor.
- Die Tests der Anwendung haben bisher X = 384 an mehreren Stellen fest eingetragen. Neue Tests müssen X aus den Sollwerten oder dem Szenario nehmen.

## Requirements *(mandatory)*

### Functional Requirements

**Plattengrößen**

- **FR-001**: Szenarien MÜSSEN Plattengrößen deutlich unter und über 32 MiB beschreiben können. Neben der vorhandenen Dateigröße bleibt die Plattengröße für VICE (`disk_size`) wie bisher möglich.
- **FR-002**: Mindestens zwei neue Szenarien MÜSSEN mitgeliefert werden: eine sehr kleine Platte und eine große Platte, jeweils mit mehreren Partitionen verschiedener Typen. Die kleinste und größte Größe legt der Plan fest, nachdem geklärt ist, welche Größen `create sys` und VICE annehmen. Die große Platte MUSS mindestens 256 MiB groß sein.
- **FR-003**: Bei der großen Platte MUSS mindestens eine Partition so weit hinten liegen, dass ihr Start über 32 MiB hinaus liegt.
- **FR-003a**: Beim Laden MUSS das Werkzeug prüfen, dass die Plattengröße für den Startblock und die 2048 Blöcke dahinter reicht (bei Vorgabe 384 mindestens 2432 Blöcke). Eine Obergrenze wird nicht geprüft.
- **FR-004**: Die Testsuite MUSS für jedes Größen-Szenario prüfen: Partitionsliste wie `$=P`, Laufwerkstabelle, Ende des verfügbaren Bereichs passend zur Plattengröße und Aufteilung der Partitionen ohne Überlappung.

**Startversatz**

- **FR-005**: Eine Szenariodatei MUSS optional einen Startblock für `create sys` angeben können. Fehlt er, gilt wie bisher die Vorgabe 384.
- **FR-006**: Beim Laden MUSS das Werkzeug den Startblock prüfen: nur Werte, die `create sys` annimmt und die die Signatursuche der Anwendung finden kann (Vielfache von 128), und nur so groß, dass das System auf die Platte passt. Die Meldung nennt Datei, Feld und Grund und kommt, bevor VICE startet.
- **FR-007**: Das Werkzeug MUSS den Startblock bei `create sys` eingeben und prüfen, dass das Laufwerk danach mit HD-DOS bootet.
- **FR-008**: Mindestens ein neues Szenario MUSS einen Startblock kleiner als 384 verwenden und mindestens eines einen größer als 384, jeweils mit angelegten Partitionen. Ist 0 zulässig, MUSS eines davon Startblock 0 verwenden.
- **FR-009**: Scrubben, Erlaubnisliste und der Vergleich der Auswertung vor und nach dem Scrubben MÜSSEN mit dem tatsächlichen X des Abbilds rechnen.
- **FR-010**: Die Sollwerte MÜSSEN den Startblock des Szenarios enthalten. Die Testsuite MUSS prüfen, dass die Anwendung die Signatur genau bei diesem X findet und Konfigurationsblock, Laufwerkstabelle und Partitionstabelle daraus richtig liest.

**Reste in Folgesektoren**

- **FR-011**: Mindestens ein neues Szenario MUSS über Anlege- und Löschschritte Reste in mindestens zwei Folgesektoren der Partitionstabelle erzeugen (Nummern ≥ 8). Mindestens ein Folgesektor MUSS außerdem belegte Einträge enthalten.
- **FR-012**: Die Testsuite MUSS für dieses Abbild die Zahl der übersprungenen leeren Einträge je Sektor im Analyse-Log prüfen. Der Sollwert ergibt sich aus den Schritten des Szenarios.

**Gemeinsam**

- **FR-013**: Das Feature DARF HD-Tools nicht anders bedienen als bisher. Neu ist nur die Eingabe des Startblocks bei `create sys`.
- **FR-014**: Alle neuen Abbilder MÜSSEN wie bisher gescrubbt, komprimiert und mit Sollwerten und Manifesteintrag unter `test_data/real/` abgelegt werden. Ein erneutes Erzeugen mit derselben VICE-Version MUSS byte-gleiche Abbilder liefern.
- **FR-015**: Die bisherigen Szenarien MÜSSEN nach dem Feature unverändert erzeugt werden (`UNVERÄNDERT`), und alle bisherigen Tests MÜSSEN weiter bestehen.
- **FR-016**: Analyse-Log: Die Auswertung selbst ändert sich nicht. Die neuen Tests MÜSSEN für jedes neue Abbild prüfen, dass das Analyse-Log keine Fehler enthält und nur die Hinweise zeigt, die das Szenario erwartet. Findet sich beim Prüfen ein Fehler der Auswertung, wird er als eigener Bugfix behandelt und mit dem Analyse-Log mitgezogen (CLAUDE.md, Spec 017).
- **FR-017**: Die README des Werkzeugs MUSS das neue Feld für den Startblock, die zulässigen Plattengrößen und die neuen Szenarien beschreiben. `docs/OFFENE_PUNKTE.md` MUSS nach der Umsetzung aktualisiert werden: Plattengrößen, Startversatz und Reste in Folgesektoren werden abgehakt, offen bleiben mehrere LUNs/IDs mit Löschfehler.

### Key Entities

- **Szenario**: Name, Beschreibung, Dateigröße, optional Plattengröße für VICE, erwartete Hinweise, Schritte bzw. Partitionen und neu optional ein **Startblock**.
- **Startblock (X)**: Block in 512-Byte-Einheiten, an dem `create sys` das System anlegt. Die Signatur liegt bei X · 512 + `$5F0`. Vorgabe 384.
- **Sollwerte**: Liste `$=P` des C64, Laufwerksstatus, Werte aus dem Szenario und neu der Startblock.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Jedes neue Szenario lässt sich mit einem einzigen Befehl ohne weitere Eingaben erzeugen.
- **SC-002**: Zwei aufeinanderfolgende Läufe für alle neuen Szenarien liefern beim zweiten Lauf `UNVERÄNDERT`. Die bisherigen fünf Szenarien bleiben `UNVERÄNDERT`.
- **SC-003**: Echte Abbilder decken danach mindestens drei verschiedene Plattengrößen und mindestens drei verschiedene Startblöcke ab (bisher jeweils im Wesentlichen einen).
- **SC-004**: Die neuen Tests laufen ohne VICE und bestehen. Die gesamte Testsuite besteht weiter ohne zusätzliche Skips und dauert durch die neuen Abbilder höchstens 30 Sekunden länger.
- **SC-005**: Jede neue eingecheckte Datei unter `test_data/real/` ist höchstens 1 MiB groß.
- **SC-006**: Die Zählung der leeren Einträge im Analyse-Log ist an echten Abbildern für mindestens drei Sektoren der Partitionstabelle geprüft.

## Assumptions

- `create sys` fragt den Startblock ab und nimmt andere Werte als 384 an. Welche Werte zulässig sind (Untergrenze, Schrittweite, Obergrenze), ergibt sich aus dem BASIC-Listing von `create sys` und wird im Plan festgehalten.
- Die Plattengröße nimmt `create sys` aus der Datei bzw. aus `-drive8fixedsize` (README, Spec 021). Welche Größen VICE und `create sys` annehmen, klärt der Plan.
- Die Dauer von `build --all` wächst mit jedem Szenario. Für dieses Feature gilt kein festes Zeitziel für `build --all`. Die Laufzeit von `volle_tabelle` wird getrennt als Refactoring untersucht.
- Die Auswertung der Anwendung behandelt X, Plattengröße und Reste schon heute allgemein. Das Feature ändert die Auswertung voraussichtlich nicht.
- Mehrere LUNs/IDs und der Löschfehler über mehrere SCSI-Laufwerke gehören nicht zu diesem Feature (Spec 024).
- Der Patch von HD-Tools (`$5043` = `$6F`) ist aktiv. VICE 3.9, ROMs und die HD-System-Disk sind wie für Spec 021 eingerichtet.
