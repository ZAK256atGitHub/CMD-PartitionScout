# Feature Specification: Mehrere SCSI-Laufwerke (IDs/LUNs) im Testdaten-Generator

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-16

**Status**: Implemented

**Input**: User description: "VICE-Testdaten-Generator (tools/vice_testdata/): Szenarien mit mehreren SCSI-Laufwerken (IDs/LUNs). VICE bindet neben der .dhd-Datei automatisch LUN-Dateien .S<ID><LUN> im selben Ordner ein (docs/Vice CMD HD LUN.md). Ziel: echte Abbilder aus DHD-Datei plus LUN-Dateien erzeugen, bei denen HD-DOS bzw. HD-Tools Partitionen über mehrere Laufwerke verteilt; Sollwerte wie bisher per $=P; Ablage gescrubbt unter test_data/real/ inklusive LUN-Dateien (Manifest, Fixture real_image, xz). Teil davon: den in der VICE-Doku genannten Fehler beim Löschen von Partitionen über mehrere SCSI-Laufwerke nachstellen und festhalten, was dabei in Partitionstabelle und Laufwerkstabelle passiert (die Anwendung liest keine Partitionsinhalte, beobachtbar sind nur Tabellen und Lage). Damit sollen die drei drive56-Tests, die den nicht eingecheckten Ordner test_data/drive56/ brauchen, abgelöst werden, und die synthetischen Fixtures in tests/lun_fixtures.py gegen echte Abbilder gegengeprüft werden. Offen und zuerst zu klären (Vorversuch): wie mehrere Laufwerke in die Laufwerkstabelle kommen – create sys legt nur ein Laufwerk an, HD-Tools 1.12 hat kein Menü dafür; möglich sind Erkennung durch Boot-ROM/HD-DOS beim Start, Installationsmodus oder ein anderes Programm der System-Disk. Analyse-Log prüfen: Auswertung voraussichtlich unverändert, Tests müssen Hinweise zu Laufwerken (DiskNote) und Aufteilung der Partitionen abdecken. Feature Branch: nicht erstellt (direkt auf master). Nicht enthalten: Gepackte Abbilder direkt öffnen, Community-Abbilder."

Hintergrund: Spec 012 (`specs/012-cmd-hd-scsi-luns/`, LUN-Dateien in der Anwendung), Spec 015 (gekürzte Laufwerke), Spec 021–023 (Testdaten-Generator) und die offenen Punkte „Weitere VICE-Szenarien“, „`drive56`-Skips ablösen“ und „Synthetische Fixtures in VICE gegenprüfen“ in `docs/OFFENE_PUNKTE.md`.

## Clarifications

### Session 2026-12-16

- Q: Soll das Ersatzszenario für die `drive56`-Tests den Satz vollständig nachbilden oder nur dieselben Merkmale kleiner abdecken? → A: Vollständige Nachbildung (55 Laufwerke in der Tabelle plus eine LUN-Datei außerhalb, ca. 1,6 GB Rohdaten).
- Q: In welcher Reihenfolge sollen die Laufwerke beim Nachbau von `drive56` in der Laufwerkstabelle stehen? → A: Nicht in ID/LUN-Reihenfolge wie bei `drive56`, sondern bewusst gemischt, damit später eine Sortierung in der grafischen Anzeige umgesetzt und geprüft werden kann.

## User Scenarios & Testing *(mandatory)*

Akteure: der **Entwickler**, der mit dem Testdaten-Generator Abbilder erzeugt und eincheckt, und die **Testsuite**, die die eingecheckten Abbilder verwendet (lokal und in CI, ohne VICE).

### User Story 1 - Klären, wie mehrere Laufwerke entstehen (Priority: P1)

Als Entwickler möchte ich zuerst wissen, wie eine CMD HD in VICE zu einer Laufwerkstabelle mit mehreren SCSI-Laufwerken kommt. `create sys` trägt nur ein Laufwerk ein, und HD-Tools 1.12 hat kein Menü dafür. Ohne diese Antwort lässt sich kein Szenario beschreiben.

**Why this priority**: Alle weiteren Stories hängen davon ab. Ist es in VICE nicht möglich, ändert sich der Umfang des Features grundlegend.

**Independent Test**: Der Vorversuch ist dokumentiert: Welche Schritte zu einer Laufwerkstabelle mit mehreren Einträgen führen, oder warum das in VICE nicht geht. Die Anwendung wertet ein dabei entstandenes Abbild samt LUN-Dateien aus.

**Acceptance Scenarios**:

1. **Given** eine leere DHD-Datei und weitere leere LUN-Dateien im selben Ordner, **When** der Entwickler die im Vorversuch gefundenen Schritte ausführt, **Then** enthält die Laufwerkstabelle danach einen Eintrag je Laufwerk, und die Anwendung zeigt jedes Laufwerk mit seiner ID, LUN und Größe.
2. **Given** der Vorversuch zeigt, dass mehrere Laufwerke in VICE nicht entstehen können, **When** das Ergebnis festgehalten ist, **Then** endet das Feature mit dieser Dokumentation und einem offenen Punkt, ohne Szenarien zu erzeugen (siehe Annahmen).

---

### User Story 2 - Szenario mit Partitionen über mehrere Laufwerke (Priority: P1)

Als Entwickler möchte ich ein Szenario beschreiben, das neben der DHD-Datei LUN-Dateien mit festen Größen anlegt, HD-DOS installiert und Partitionen so anlegt, dass sie auf mehreren Laufwerken liegen, darunter mindestens eine, die über die Grenze zweier Laufwerke reicht. Das Ergebnis soll wie bisher gescrubbt mit Sollwerten eingecheckt werden, und zwar samt LUN-Dateien.

**Why this priority**: Die Aufteilung über mehrere Laufwerke ist an echten Abbildern bisher nur am nicht eingecheckten Satz `drive56` geprüft. Sie bestimmt die Darstellung in der Laufwerks- und Partitionsansicht.

**Independent Test**: `build <szenario>` aufrufen. Danach liegen DHD-Datei, LUN-Dateien, Sollwerte und Manifesteintrag unter `test_data/real/`, und `pytest` prüft sie ohne VICE.

**Acceptance Scenarios**:

1. **Given** eine Szenariodatei nennt die Laufwerke mit ID, LUN und Größe, **When** der Entwickler `build <szenario>` aufruft, **Then** legt das Werkzeug die Dateien an, richtet die Laufwerke ein, legt die Partitionen an und legt alle Dateien gescrubbt und komprimiert ab.
2. **Given** das eingecheckte Abbild, **When** die Testsuite es entpackt, **Then** liegen DHD-Datei und LUN-Dateien mit den richtigen Namen im selben Ordner, und ihre Prüfsummen stimmen mit dem Manifest überein.
3. **Given** dasselbe Abbild, **When** die Anwendung es auswertet, **Then** stimmt ihre Partitionsliste mit der Liste `$=P` des C64 überein, die Laufwerkstabelle nennt jedes Laufwerk, und eine Partition über die Laufwerksgrenze wird in ihre Teile auf den Laufwerken aufgeteilt.
4. **Given** dasselbe Abbild, **When** das Analyse-Log aufgebaut wird, **Then** enthält es keine Fehler und nur die Hinweise, die das Szenario erwartet.
5. **Given** ein Szenario mit nur der DHD-Datei, **When** es nach diesem Feature erneut erzeugt wird, **Then** bleibt es byte-gleich (`UNVERÄNDERT`), samt Manifesteintrag und Sollwerten.

---

### User Story 3 - Löschfehler über mehrere Laufwerke nachstellen (Priority: P2)

Als Entwickler möchte ich ein Szenario, das eine Partition löscht, während Partitionen über mehrere Laufwerke verteilt sind, so wie es die VICE-Doku als fehlerträchtig beschreibt. Das Werkzeug soll festhalten, was HD-Tools bzw. das Boot-ROM dabei in Partitionstabelle und Laufwerkstabelle hinterlässt, und die Anwendung soll dieses Ergebnis ohne Absturz und mit nachvollziehbaren Hinweisen auswerten.

**Why this priority**: Solche Abbilder kommen bei echten Nutzern vor. Die Anwendung soll sie nicht falsch darstellen, auch wenn die Daten in den Partitionen beschädigt sind. Gegenüber dem Erzeugen und Prüfen der Grundfälle ist das aber nachrangig.

**Independent Test**: `build <szenario>` aufrufen und danach `pytest` ausführen. Die Sollwerte halten Tabellen und Lage nach dem Löschen fest, die Tests prüfen die Auswertung der Anwendung dagegen.

**Acceptance Scenarios**:

1. **Given** Partitionen auf mehreren Laufwerken, **When** das Werkzeug eine Partition löscht, hinter der Partitionen auf einem anderen Laufwerk liegen, **Then** legt es das Ergebnis ab, auch wenn HD-Tools dabei Partitionen falsch verschiebt, und die Sollwerte halten die Liste `$=P` und die Lage aller Partitionen nach dem Löschen fest.
2. **Given** das eingecheckte Abbild, **When** die Anwendung es auswertet, **Then** stürzt sie nicht ab, ihre Partitionsliste stimmt mit `$=P` überein, und Auffälligkeiten wie Überlappungen oder Partitionen hinter dem Ende eines Laufwerks erscheinen als Hinweise in der Ansicht und im Analyse-Log.
3. **Given** das Ergebnis des Löschens, **When** der Entwickler die README liest, **Then** beschreibt sie, was beim Löschen über mehrere Laufwerke beobachtet wurde.

---

### User Story 4 - `drive56`-Tests ablösen und synthetische Fixtures gegenprüfen (Priority: P2)

Als Entwickler möchte ich, dass die Tests, die heute den nicht eingecheckten Ordner `test_data/drive56/` brauchen und sonst übersprungen werden, auf eingecheckte echte Abbilder umgestellt werden. Außerdem sollen die Annahmen der synthetischen Fixtures in `tests/lun_fixtures.py` mit echten Abbildern verglichen werden.

**Why this priority**: Übersprungene Tests prüfen in CI nichts. Ob die synthetischen Fixtures die echten Strukturen richtig nachbilden, ist bisher unbelegt.

**Independent Test**: `pytest -rs` in einem frischen Klon: Kein Test wird mehr wegen `test_data/drive56/` übersprungen.

**Acceptance Scenarios**:

1. **Given** ein frischer Klon ohne `test_data/drive56/`, **When** die Testsuite läuft, **Then** werden die bisher übersprungenen Prüfungen (viele Laufwerke, eine LUN-Datei, die nicht in der Laufwerkstabelle steht, Endmarke der Laufwerkstabelle, Ansicht mit allen Laufwerken) mit eingecheckten Abbildern ausgeführt und bestehen.
2. **Given** ein echtes Abbild mit mehreren Laufwerken, **When** die Testsuite es mit den Annahmen der synthetischen Fixtures vergleicht (Lage von Konfigurationsblock, Laufwerkstabelle und Partitionstabelle, Format der Einträge), **Then** sind Übereinstimmungen und Abweichungen in einem Test festgehalten; Abweichungen führen zu einer Korrektur der Fixtures oder zu einem offenen Punkt.

---

### Edge Cases

- Eine LUN-Datei liegt im Ordner, steht aber nicht in der Laufwerkstabelle (wie `drive56.s67`). Die Anwendung zeigt sie mit dem Hinweis „nicht in Laufwerkstabelle“.
- Die Laufwerkstabelle nennt ein Laufwerk, zu dem keine LUN-Datei vorhanden ist. Das entspricht „Datei fehlt“ in der Anwendung und lässt sich mit einem eingecheckten Abbild prüfen, indem eine LUN-Datei beim Entpacken bewusst weggelassen wird.
- Die Laufwerkstabelle nennt die Laufwerke nicht in ID/LUN-Reihenfolge. Die Lage auf der Platte (Startblöcke) folgt der Tabelle, die Anzeige heute der ID/LUN-Reihenfolge. Eine Partition über eine Laufwerksgrenze liegt dann auf zwei Laufwerken, die in der ID/LUN-Reihenfolge nicht nebeneinander stehen.
- Ob sich die Reihenfolge der Laufwerke in der Tabelle überhaupt wählen lässt, hängt davon ab, wie die Laufwerke eingetragen werden (Vorversuch). Lässt sie sich nicht wählen, hält der Vorversuch das fest, und FR-011 wird mit der Reihenfolge erfüllt, die HD-DOS erzeugt.
- Eine Partition reicht über das Ende eines Laufwerks auf das nächste. Die Anwendung teilt sie auf, die Teile werden fortlaufend nummeriert.
- LUN-Dateien unterschiedlicher Größe. Die Laufwerkstabelle nennt Startblöcke, die sich aus den Größen der vorigen Laufwerke ergeben.
- Viele Laufwerke (z. B. alle IDs und LUNs wie bei `drive56`): Rohdaten können bei 56 Dateien mehrere GB groß werden. Die eingecheckten Dateien müssen trotzdem klein bleiben, und die Tests dürfen beim Entpacken nicht viel Platz belegen.
- Der Löschfehler beschädigt Partitionsdaten, die die Anwendung nicht liest. Das Feature prüft nur Tabellen und Lage. Ob die Daten heil sind, wird nicht geprüft.
- Der Vorversuch zeigt, dass VICE nur eine Teilmenge kann (z. B. LUNs einer ID, aber keine weiteren IDs). Das Feature deckt dann diese Teilmenge ab und hält den Rest als offenen Punkt fest.
- Scrubben nullt LUN-Dateien vollständig, wie schon bei Community-Abbildern (Spec 021). Auf LUN-Dateien liegen keine Strukturen, die die Anwendung auswertet: Laufwerkstabelle und Partitionstabelle stehen auf der DHD-Datei, von LUN-Dateien wertet die Anwendung nur Name und Größe aus (research.md R6).

## Requirements *(mandatory)*

### Functional Requirements

**Vorversuch**

- **FR-001**: Vor jeder Umsetzung MUSS ein Vorversuch klären und dokumentieren, wie in VICE 3.9 eine Laufwerkstabelle mit mehreren SCSI-Laufwerken entsteht (Erkennung beim Start, Installationsmodus, Konfigurationsmodus, ein Programm der System-Disk oder anderes) und ob sich Partitionen auf ein weiteres Laufwerk bzw. über eine Laufwerksgrenze anlegen lassen.
- **FR-002**: Das Ergebnis des Vorversuchs MUSS als Nachtrag in der Recherche des Features und in `docs/OFFENE_PUNKTE.md` stehen. Ist die Antwort „geht nicht“, endet das Feature mit dieser Dokumentation; die Stories 2 bis 4 entfallen dann (Annahmen).

**Szenarien und Ablage**

- **FR-003**: Eine Szenariodatei MUSS weitere Laufwerke mit SCSI-ID, LUN und Größe beschreiben können. Fehlt die Angabe, gibt es wie bisher nur die DHD-Datei.
- **FR-004**: Beim Laden MUSS das Werkzeug die Laufwerke prüfen: ID 0–6, LUN 0–7, ID 0/LUN 0 ist die DHD-Datei selbst, keine Dopplungen, Größe als Vielfaches von 512. Die Meldung nennt Datei, Feld und Grund und kommt, bevor VICE startet.
- **FR-005**: Das Werkzeug MUSS die LUN-Dateien mit den Namen anlegen, die VICE erwartet (gleicher Stamm wie die DHD-Datei, Endung `.S<ID><LUN>` bzw. `.s<ID><LUN>`), und die Laufwerke so einrichten, wie es der Vorversuch ermittelt hat.
- **FR-006**: Optional MUSS ein Szenario eine LUN-Datei beschreiben können, die im Ordner liegt, aber nicht in die Laufwerkstabelle eingetragen wird.
- **FR-007**: Manifest, Ablage und das Fixture der Tests MÜSSEN Szenarien mit mehreren Dateien unterstützen: je Datei Name, Größe, Prüfsummen und genullte Bereiche; alle Dateien gescrubbt und komprimiert unter `test_data/real/`; beim Entpacken alle Dateien in einen gemeinsamen Ordner, mit Prüfung der Prüfsummen und ohne viel Platz zu belegen (wie seit Spec 023).
- **FR-008**: Das Scrubben MUSS für Szenarien des Generators die Strukturen auf allen Dateien erhalten, die die Anwendung auswertet, und alles andere nullen. Der Vergleich der Auswertung vor und nach dem Scrubben MUSS alle Dateien umfassen.
- **FR-009**: Bestehende Szenarien mit nur der DHD-Datei MÜSSEN gültig bleiben und byte-gleich erzeugt werden (`UNVERÄNDERT`), ihr Manifesteintrag und ihre Sollwerte ebenfalls.

**Neue Szenarien**

- **FR-010**: Mindestens ein Szenario MUSS mehrere Laufwerke mit verschiedenen Größen haben, Partitionen auf mindestens zwei Laufwerken und mindestens eine Partition über eine Laufwerksgrenze.
- **FR-011**: Mindestens ein Szenario MUSS den lokalen Satz `drive56` nachbilden: dieselben 55 Laufwerke (IDs und LUNs) mit denselben Dateigrößen in der Laufwerkstabelle, eine Endmarke und zusätzlich eine LUN-Datei `.s67`, die nicht in der Laufwerkstabelle steht. Anders als bei `drive56` stehen die Laufwerke in der Laufwerkstabelle nicht in ID/LUN-Reihenfolge, sondern in einer festen, im Szenario beschriebenen gemischten Reihenfolge; ID 0/LUN 0 (die DHD-Datei mit dem System) bleibt das erste Laufwerk. Die Startblöcke folgen damit der Reihenfolge in der Tabelle und nicht der ID/LUN-Reihenfolge. Das Abbild dient später als Grundlage für eine Sortierung in der grafischen Anzeige (offener Punkt).
- **FR-011a**: Die Tests MÜSSEN für dieses Szenario die Erwartungen der drei bisherigen `drive56`-Tests übernehmen (56 Laufwerke, Hinweis „nicht in Laufwerkstabelle“ bei `.s67`, Startblock der Endmarke, Ansicht in unter 2 s), angepasst an die gemischte Reihenfolge. Zusätzlich MÜSSEN sie prüfen, dass jedes Laufwerk den Startblock aus seiner Position in der Laufwerkstabelle bekommt und dass die heutige Anzeige nach ID/LUN geordnet ist; diese Prüfung hält den heutigen Stand fest, damit eine spätere Sortierung bewusst davon abweicht.
- **FR-012**: Mindestens ein Szenario MUSS eine Partition löschen, hinter der Partitionen auf einem anderen Laufwerk liegen (Löschfehler laut VICE-Doku). Die Sollwerte MÜSSEN `$=P` und die Lage nach dem Löschen festhalten, unabhängig davon, ob HD-Tools dabei korrekt arbeitet.

**Tests**

- **FR-013**: Die Testsuite MUSS für jedes neue Abbild prüfen: Partitionsliste wie `$=P`, Laufwerke mit ID, LUN, Startblock und Größe wie in der Laufwerkstabelle, Aufteilung von Partitionen über Laufwerksgrenzen, erwartete Hinweise der Laufwerke (z. B. „nicht in Laufwerkstabelle“, „Datei fehlt“) und ein Analyse-Log ohne Fehler und nur mit erwarteten Hinweisen.
- **FR-014**: Die drei bisher übersprungenen Tests mit `test_data/drive56/` MÜSSEN auf eingecheckte Abbilder umgestellt werden oder durch gleichwertige Tests ersetzt werden, die nie übersprungen werden.
- **FR-015**: Mindestens ein Test MUSS die Annahmen von `tests/lun_fixtures.py` mit einem echten Abbild mit mehreren Laufwerken vergleichen. Abweichungen werden behoben oder als offener Punkt eingetragen.

**Analyse-Log und Dokumentation**

- **FR-016**: Analyse-Log: Die Auswertung ändert sich voraussichtlich nicht. Zeigt sich beim Prüfen, besonders beim Löschfehler-Szenario, ein Fehler oder eine Lücke der Auswertung, wird das als eigener Bugfix behandelt und das Analyse-Log mitgezogen (CLAUDE.md, Spec 017). Die neuen Tests MÜSSEN die Hinweise zu Laufwerken und zur Aufteilung der Partitionen im Analyse-Log abdecken.
- **FR-017**: Die README des Werkzeugs MUSS das Format für weitere Laufwerke, den im Vorversuch gefundenen Ablauf, die neuen Szenarien und die Beobachtungen zum Löschfehler beschreiben. `docs/OFFENE_PUNKTE.md` MUSS aktualisiert werden: Punkte „Weitere VICE-Szenarien“, „`drive56`-Skips ablösen“ und „Synthetische Fixtures gegenprüfen“ abhaken oder mit Rest stehen lassen.

### Key Entities

- **Szenario**: wie bisher, neu mit einer Liste weiterer **Laufwerke**.
- **Laufwerk**: SCSI-ID, LUN, Größe, ob es in die Laufwerkstabelle eingetragen wird. ID 0/LUN 0 ist die DHD-Datei.
- **Abbildsatz**: DHD-Datei plus LUN-Dateien eines Szenarios; wird gemeinsam gescrubbt, komprimiert, im Manifest geführt und entpackt.
- **Sollwerte**: Liste `$=P` des C64, Laufwerksstatus, Werte aus dem Szenario, neu die Laufwerke.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Der Vorversuch ist abgeschlossen und dokumentiert, bevor Code am Werkzeug geändert wird.
- **SC-002**: In einem frischen Klon wird kein Test mehr wegen fehlender Testdaten übersprungen (bisher drei).
- **SC-003**: Echte Abbilder decken danach mindestens zwei SCSI-IDs oder mindestens drei LUNs, eine Partition über eine Laufwerksgrenze und eine LUN-Datei außerhalb der Laufwerkstabelle ab.
- **SC-004**: Jedes neue Szenario lässt sich mit einem einzigen Befehl ohne weitere Eingaben erzeugen; ein zweiter Lauf meldet `UNVERÄNDERT`. Die bisherigen zehn Szenarien bleiben `UNVERÄNDERT`.
- **SC-005**: Die eingecheckten Dateien eines neuen Szenarios sind zusammen höchstens 2 MiB groß, auch beim Nachbau von `drive56` mit 56 Dateien.
- **SC-006**: Die Testsuite wird durch die neuen Abbilder um höchstens 30 Sekunden langsamer und belegt beim Entpacken insgesamt höchstens 500 MB.

## Assumptions

- VICE 3.9 bindet LUN-Dateien `.S<ID><LUN>` im Ordner der DHD-Datei automatisch ein ([VICE-Handbuch, Abschnitt 1.4 „The disk drive emulation“](https://vice-emu.sourceforge.io/vice_1.html#SEC42)). Ob HD-DOS sie ohne Weiteres in die Laufwerkstabelle übernimmt, ist offen und Gegenstand des Vorversuchs.
- Geht es in VICE gar nicht, wird der Umfang auf den Vorversuch und die Dokumentation beschränkt. Die `drive56`-Skips bleiben dann bestehen, und ein offener Punkt hält alternative Wege fest (z. B. Community-Abbilder). Das gilt ohne Rückfrage als vereinbart.
- Die Anwendung liest keine Partitionsinhalte. Beim Löschfehler wird nur geprüft, was in Partitionstabelle und Laufwerkstabelle steht und wie die Anwendung es darstellt.
- Das Löschen nutzt die vorhandene Bedienung von HD-Tools (Spec 022). Neue Bedienung kommt nur hinzu, wenn der Vorversuch sie für das Einrichten der Laufwerke verlangt.
- Der Nachbau von `drive56` braucht beim Erzeugen ca. 1,6 GB Platz im Arbeitsordner des Werkzeugs. Die Erzeugung darf entsprechend länger dauern; ein festes Zeitziel gibt es dafür nicht.
- Der Patch von HD-Tools (`$5043` = `$6F`) ist aktiv. VICE 3.9, ROMs und die HD-System-Disk sind wie für Spec 021 eingerichtet.
- Gepackte Abbilder direkt öffnen und Community-Abbilder gehören nicht zu diesem Feature.
