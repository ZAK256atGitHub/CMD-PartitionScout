# Feature Specification: Altes System unter neuem System im Testdaten-Generator

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-16

**Status**: Implemented

**Input**: User description: "VICE-Testdaten-Generator (tools/vice_testdata/), Spec 026 „Altes System unter neuem System“ (Feature Branch: nicht erstellt, direkt auf master). Szenarien sollen mehrere Installationen von HD-DOS beschreiben können: eine Liste [[install]] mit start_block und clear_below (true/false), optional mit Partitionen zwischen den Installationen, damit das alte System eine eigene, abweichende Partitionstabelle hat. Das bestehende Feld start_block bleibt rückwärtskompatibel. Neues Szenario altes_system: zuerst create sys bei Startblock 384, Partition ALT anlegen, danach create sys bei z. B. 4096 mit N bei „CLEAR AREA BELOW SYSTEM?“ und Partition NEU anlegen. Ziel: klären, welches System echtes HD-DOS benutzt (Orakel $=P), und prüfen, was CMD PartitionScout zeigt. Die Signatursuche (find_cmd_hd_signature in src/cmd_partitionscout/dhd_analysis.py) nimmt heute die erste gefundene Signatur (X aufsteigend in 128er-Schritten) und würde vermutlich das alte System finden. Zusätzlich neues Szenario start_max mit start_block = 32640 (Obergrenze von create sys; bisher eingecheckt sind 0, 384 und 4096). Vor dem Plan ein Spike in VICE: Fragt create sys beim zweiten Lauf etwas anderes? Was listet $=P nach Neustart? Wo merkt sich HD-DOS die Lage? Ergebnisse in research.md. Das Analyse-Log ist betroffen, falls die Signatursuche geändert wird (signature_candidates, Log-Schritt Signatursuche, GLOSSARY, Nachbildungen evaluate.py und analyse() in tests/test_analysis_log.py). Wie die Anwendung bei mehreren Signaturen reagieren soll (HD-DOS folgen, Hinweis auf weitere Signatur, beides), wird nach dem Spike per Klärung entschieden. Abgeschlossen: beide Szenarien gebaut und gescrubbt unter test_data/real/, Tests grün, docs/OFFENE_PUNKTE.md aktualisiert."

Hintergrund: Spec 006 (Signatursuche), Spec 017 (Analyse-Log), Spec 021–024 (Testdaten-Generator, besonders Spec 023 mit `start_block`) und die offenen Punkte „Startblock an der Obergrenze 32640“ und „altes System unterhalb eines neu installierten Systems“ in `docs/OFFENE_PUNKTE.md`.

## Clarifications

### Session 2026-12-16

Vorversuch (research.md R1–R4): Ein zweites `create sys` braucht den Installationsmodus (Menüeintrag „Reset drive #8 to Installation Mode“). Mit `Y` wird das alte System gelöscht. Mit `N` schreibt HD-DOS die neue Partitionstabelle in das alte System, danach bricht `rewrite dos` mit `WRITE ERROR 4` ab. HD-DOS bootet von zwei vollständigen Systemen das untere (niedrigste Signatur), so wie die Anwendung.

- Q: Wie soll das Szenario mit altem System entstehen, wenn `create sys` allein es nicht erzeugen kann? → A: Beides: `altes_system` wird vom Werkzeug aus zwei vollständigen Installationen zusammengesetzt (unten das alte System, oben das neue; Sollwerte weiter per `$=P`), dazu `neuinstallation_abgebrochen` mit dem echten Ablauf `N` und `WRITE ERROR 4`.
- Q: Soll die Anwendung weitere Signaturen oberhalb der gewählten erwähnen? → A: Ja, als Hinweis im Analyse-Log und in der Ansicht („weitere Signatur bei X = …, von HD-DOS nicht benutzt“); die Signatursuche läuft dafür bis zum Ende der Datei weiter, gewählt wird weiter die niedrigste.

## User Scenarios & Testing *(mandatory)*

Akteure: der **Entwickler**, der mit dem Testdaten-Generator Abbilder erzeugt und eincheckt, die **Testsuite**, die die eingecheckten Abbilder ohne VICE prüft, und mittelbar der **Nutzer** von CMD PartitionScout, der ein Abbild mit zwei Systemen öffnet.

### User Story 1 - Klären, welches System HD-DOS benutzt (Priority: P1)

Als Entwickler möchte ich zuerst wissen, was passiert, wenn `create sys` auf einer CMD HD mit installiertem System noch einmal mit einem höheren Startblock läuft und der Bereich darunter nicht gelöscht wird: Fragt `create sys` dabei etwas anderes als beim ersten Mal? Welches System bootet die HD danach? Welche Partitionen listet `$=P`? Woher weiß das Boot-ROM, wo das System liegt?

**Why this priority**: Davon hängt ab, welche Sollwerte das Szenario hat und ob die Signatursuche der Anwendung falsch arbeitet. Ohne diese Antwort lässt sich die Reaktion der Anwendung nicht festlegen.

**Independent Test**: Der Vorversuch ist in der Recherche dokumentiert: Bildschirmabfolge des zweiten `create sys`, Liste `$=P` nach dem Neustart, Lage beider Signaturen in der Datei und die Auswertung der Anwendung für dieses Abbild.

**Acceptance Scenarios**:

1. **Given** eine CMD HD mit System bei Startblock 384 und einer Partition ALT, **When** der Entwickler `create sys` mit Startblock 4096 ausführt und „CLEAR AREA BELOW SYSTEM?“ mit `N` beantwortet, **Then** ist festgehalten, ob das gelingt, welche Fragen dabei kommen und ob danach beide Signaturen in der Datei stehen.
2. **Given** das Ergebnis aus Szenario 1, **When** VICE neu startet und `$=P` gelistet wird, **Then** ist festgehalten, welches System HD-DOS benutzt (erkennbar an den gelisteten Partitionen), und ob die Anwendung dasselbe System zeigt.
3. **Given** `create sys` erzeugt allein kein brauchbares zweites System (Ergebnis des Vorversuchs), **When** das festgehalten ist, **Then** entsteht `altes_system` durch Zusammensetzen zweier Installationen, und der gescheiterte Ablauf wird als eigenes Szenario festgehalten (Clarifications).

---

### User Story 2 - Szenario mit mehreren Installationen (Priority: P1)

Als Entwickler möchte ich in einer Szenariodatei mehrere Installationen beschreiben, je mit Startblock und eigenen Partitionen. Das Werkzeug soll daraus auf zwei Wegen ein Abbild machen: **zusammengesetzt** (jede Installation auf eigener leerer Platte, das Ergebnis besteht unterhalb des oberen Startblocks aus dem unteren System und ab dort aus dem oberen) und **nacheinander** (zweites `create sys` im Installationsmodus auf derselben Platte, mit der Antwort auf „CLEAR AREA BELOW SYSTEM?“, auch wenn die Installation dabei scheitert). So entstehen `altes_system` und `neuinstallation_abgebrochen`. Beide sollen wie bisher gescrubbt mit Sollwerten eingecheckt werden.

**Why this priority**: Nur ein eingechecktes echtes Abbild prüft dauerhaft und ohne VICE, welches System die Anwendung findet.

**Independent Test**: `build altes_system` aufrufen. Danach liegen Abbild, Sollwerte und Manifesteintrag unter `test_data/real/`, und `pytest` prüft sie ohne VICE.

**Acceptance Scenarios**:

1. **Given** eine Szenariodatei mit zwei zusammenzusetzenden Installationen und je eigenen Partitionen, **When** der Entwickler `build altes_system` aufruft, **Then** baut das Werkzeug beide Installationen, setzt das Abbild zusammen, holt `$=P` vom zusammengesetzten Abbild und legt das Ergebnis gescrubbt und komprimiert ab.
1a. **Given** eine Szenariodatei mit einer zweiten Installation nacheinander, `N` bei „CLEAR AREA BELOW SYSTEM?“ und dem erwarteten Abbruch, **When** der Entwickler `build neuinstallation_abgebrochen` aufruft, **Then** setzt das Werkzeug den Installationsmodus, führt `create sys` aus, prüft, dass der erwartete Abbruch (`WRITE ERROR 4`) kommt, und legt das Abbild samt Sollwerten ab; ein unerwarteter Erfolg oder ein anderer Fehler bricht den Bau ab.
2. **Given** das Abbild mit zwei Systemen, **When** es gescrubbt wird, **Then** bleiben Konfigurationsblock, Laufwerkstabelle und Partitionstabelle **beider** Systeme erhalten, damit die Auswertung vor und nach dem Scrubben gleich ist.
3. **Given** bestehende Szenarien mit `start_block` oder ohne Angabe, **When** sie nach diesem Feature erneut erzeugt werden, **Then** bleiben sie byte-gleich (`UNVERÄNDERT`), samt Manifesteintrag und Sollwerten.
4. **Given** eine Szenariodatei mit fehlerhaften Installationen (z. B. ungültiger Startblock, zweite Installation unterhalb der ersten, `start_block` und Installationsliste zugleich), **When** sie geladen wird, **Then** meldet das Werkzeug Datei, Feld und Grund, bevor VICE startet.

---

### User Story 3 - Anwendung findet das richtige System (Priority: P1)

Als Nutzer von CMD PartitionScout möchte ich bei einem Abbild mit altem und neuem System die Partitionen sehen, die meine CMD HD tatsächlich benutzt, und erfahren, dass noch ein weiteres System in der Datei steht.

**Why this priority**: Zeigt die Anwendung das alte System, sind alle Ansichten falsch: Partitionen, Lage, Konfigurationsblock. Das wäre ein echter Fehler.

**Independent Test**: Die Testsuite wertet `altes_system` aus und vergleicht Partitionsliste und Startblock mit den Sollwerten von HD-DOS; das Analyse-Log enthält einen Eintrag zur Signatursuche, der beide Fundstellen nennt.

**Acceptance Scenarios**:

1. **Given** das eingecheckte Abbild `altes_system`, **When** die Anwendung es auswertet, **Then** stimmt ihre Partitionsliste mit der Liste `$=P` überein, also mit dem System, das HD-DOS benutzt.
2. **Given** dasselbe Abbild, **When** das Analyse-Log aufgebaut wird, **Then** beschreibt der Schritt Signatursuche alle gefundenen Signaturen, welche gewählt wurde und warum. Jede weitere Signatur oberhalb der gewählten steht als Hinweis im Log, mit Stelle X und dem Zusatz, dass HD-DOS sie nicht benutzt, und derselbe Hinweis erscheint in der Ansicht.
4. **Given** das eingecheckte Abbild `neuinstallation_abgebrochen`, **When** die Anwendung es auswertet, **Then** zeigt sie das untere System, den Hinweis zur verworfenen Systempartition und den Hinweis auf die weitere Signatur, ohne Absturz.
3. **Given** ein Abbild mit nur einer Signatur (alle bisherigen Szenarien), **When** es ausgewertet wird, **Then** ändern sich Auswertung und Analyse-Log nicht, abgesehen von Formulierungen, die auch dort bewusst angepasst werden.

---

### User Story 4 - Startblock an der Obergrenze (Priority: P3)

Als Entwickler möchte ich ein Szenario `start_max` mit Startblock 32640, der Obergrenze von `create sys`, damit die Signatursuche auch am Ende ihres Suchbereichs mit einem echten Abbild geprüft ist.

**Why this priority**: Klein und unabhängig: Das Schema kann `start_block` schon. Es schließt einen offenen Punkt, deckt aber voraussichtlich keinen Fehler auf.

**Independent Test**: `build start_max` aufrufen; danach findet die Testsuite die Signatur bei X = 32640 und die Partitionen wie `$=P`.

**Acceptance Scenarios**:

1. **Given** das Szenario `start_max`, **When** der Entwickler `build start_max` aufruft, **Then** legt das Werkzeug ein Abbild mit System bei Startblock 32640 und mindestens einer Partition ab.
2. **Given** das eingecheckte Abbild, **When** die Anwendung es auswertet, **Then** findet sie die Signatur bei X = 32640, die Partitionen stimmen mit `$=P` überein, und das Analyse-Log enthält keine Fehler und nur erwartete Hinweise.

---

### Edge Cases

- `create sys` verweigert die Installation im normalen Betrieb (`?DEVICE NOT PRESENT`); die HD muss erst in den Installationsmodus (research R1).
- Das neue System liegt so, dass sein Bereich das alte System oder dessen Partitionen überschneidet (Startblöcke zu nah beieinander). Beim Zusammensetzen prüft das Werkzeug, dass alle Partitionen der unteren Installation unterhalb des oberen Startblocks enden, sonst bricht der Bau ab (research D2).
- „CLEAR AREA BELOW SYSTEM?“ mit `N` lässt auch alte Partitionsdaten stehen. Die Anwendung liest keine Partitionsinhalte; relevant sind nur Signatur, Konfigurationsblock, Laufwerkstabelle und Partitionstabelle beider Systeme.
- HD-DOS benutzt nicht das neue, sondern das alte System (z. B. weil das Boot-ROM von unten sucht). Dann ist das Verhalten der Anwendung schon richtig, und das Szenario hält das als Sollwert fest.
- Die zweite Installation liegt unterhalb der ersten (z. B. zuerst 4096, dann 384). Das Schema lehnt das ab (research D1).
- Beim Scrubben wird bisher nur das System an der gefundenen Signatur erhalten. Bleibt das alte System nicht erhalten, verliert das Abbild genau den Testfall.
- Startblock 32640 bei kleiner Platte: Das Schema prüft schon heute, dass die Platte für den Startblock reicht (Spec 023).

## Requirements *(mandatory)*

### Functional Requirements

**Vorversuch**

- **FR-001**: Vor jeder Änderung am Werkzeug oder an der Anwendung MUSS ein Vorversuch in VICE 3.9 klären und dokumentieren: den Ablauf eines zweiten `create sys` auf einer installierten HD mit höherem Startblock und `N` bei „CLEAR AREA BELOW SYSTEM?“, die Lage beider Signaturen in der Datei, die Liste `$=P` nach dem Neustart und, soweit erkennbar, wie das Boot-ROM das System findet.
- **FR-002**: Das Ergebnis MUSS in der Recherche des Features stehen und die Klärung zu User Story 3 vorbereiten (welche Signatur HD-DOS benutzt).

**Szenarien**

- **FR-003**: Eine Szenariodatei MUSS mehrere Installationen beschreiben können, je mit Startblock und eigenen Schritten (Partitionen anlegen, wie bisher auch löschen), und dazu die Art: **zusammengesetzt** (jede Installation auf eigener leerer Platte; das Abbild besteht unterhalb des Startblocks der oberen Installation aus der unteren) oder **nacheinander** (zweites `create sys` im Installationsmodus auf derselben Platte, mit Antwort auf „CLEAR AREA BELOW SYSTEM?“ und optional dem erwarteten Abbruch, z. B. `WRITE ERROR 4`).
- **FR-003a**: Das Werkzeug MUSS den Installationsmodus über das Laufwerksmenü von VICE setzen können, mit derselben Wiederholung bei nicht geöffnetem Menü wie beim Konfigurationsmodus; der Klickpunkt ist wie die übrigen einstellbar.
- **FR-003b**: Die Sollwerte (`$=P`, Laufwerksstatus) MÜSSEN vom fertigen Abbild abgeholt werden, also beim zusammengesetzten Abbild nach dem Zusammensetzen. Liefert HD-DOS keine Liste (abgebrochene Installation), halten die Sollwerte genau das fest.
- **FR-004**: Das bisherige Feld `start_block` und Szenarien ohne Installationsangabe MÜSSEN gültig bleiben und unverändert erzeugt werden (`UNVERÄNDERT`).
- **FR-005**: Beim Laden MUSS das Werkzeug die Installationen prüfen (Startblock wie bisher 0–32640 in 128er-Schritten und passend zur Plattengröße, keine widersprüchlichen Angaben) und Fehler mit Datei, Feld und Grund melden, bevor VICE startet.
- **FR-006**: Das Scrubben MUSS bei Szenarien mit mehreren Installationen die Strukturen aller Systeme erhalten, die die Anwendung auswerten kann (Signatur, Konfigurationsblock, Laufwerkstabelle, Partitionstabelle), und alles andere nullen.
- **FR-007**: Neues Szenario `altes_system` (zusammengesetzt): altes System bei 384 mit Partition(en), darüber ein neues System bei 4096 mit anderen Partitionen. Die Sollwerte halten `$=P` des zusammengesetzten Abbilds fest (laut Vorversuch das untere System).
- **FR-007a**: Neues Szenario `neuinstallation_abgebrochen` (nacheinander): System bei 384 mit Partition, danach `create sys` bei 4096 mit `N` und erwartetem `WRITE ERROR 4`.
- **FR-008**: Neues Szenario `start_max`: System bei Startblock 32640, mindestens eine Partition.

**Anwendung und Analyse-Log**

- **FR-009**: Die Anwendung MUSS bei einem Abbild mit mehreren Signaturen dasselbe System auswerten wie HD-DOS, also das mit der niedrigsten Signatur (Vorversuch R4; heute schon so).
- **FR-010**: Das Analyse-Log MUSS im Schritt Signatursuche festhalten, welche Signaturen gefunden wurden und welche gewählt wurde. Ändert sich die Signatursuche, MÜSSEN das Analyse-Log, das `GLOSSARY` und die Nachbildungen der Auswertung ohne Qt (Testdaten-Generator und Tests des Analyse-Logs) mitgezogen werden (CLAUDE.md, Spec 017).
- **FR-011**: Die Signatursuche MUSS nach der gewählten Signatur bis zum Ende der Datei weitersuchen. Jede weitere Signatur MUSS als Hinweis mit Stelle X und dem Zusatz „von HD-DOS nicht benutzt“ im Analyse-Log und in der Ansicht erscheinen (Abdeckungstest). Abbilder mit nur einer Signatur bekommen keinen neuen Hinweis.

**Tests und Dokumentation**

- **FR-012**: Die Testsuite MUSS für alle neuen Abbilder prüfen: Startblock X, Partitionsliste wie `$=P`, Analyse-Log ohne Fehler und nur mit erwarteten Hinweisen; für `altes_system` und `neuinstallation_abgebrochen` zusätzlich den Hinweis auf die weitere Signatur.
- **FR-013**: Die README des Werkzeugs MUSS das Format für mehrere Installationen, den Installationsmodus und die neuen Szenarien beschreiben. `docs/OFFENE_PUNKTE.md` MUSS aktualisiert werden: die Punkte „Startblock an der Obergrenze 32640“ und „altes System unterhalb eines neu installierten Systems“ abhaken, Befunde des Vorversuchs eintragen.

### Key Entities

- **Szenario**: wie bisher, neu mit einer geordneten Liste von **Installationen**.
- **Installation**: Startblock, Antwort auf „CLEAR AREA BELOW SYSTEM?“, die danach folgenden Schritte (Partitionen anlegen/löschen).
- **System in der Datei**: Signatur an einer Stelle X mit Konfigurationsblock, Laufwerkstabelle und Partitionstabelle; ein Abbild kann mehrere enthalten, HD-DOS benutzt eines.
- **Sollwerte**: Liste `$=P`, Laufwerksstatus, Werte aus dem Szenario, neu die Startblöcke aller Installationen.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Der Vorversuch ist abgeschlossen und dokumentiert, bevor Code am Werkzeug oder an der Anwendung geändert wird.
- **SC-002**: Für `altes_system` zeigt die Anwendung genau die Partitionen, die HD-DOS listet (100 % Übereinstimmung mit `$=P`), und Analyse-Log und Ansicht nennen jede weitere Signatur in der Datei.
- **SC-003**: Jedes neue Szenario lässt sich mit einem einzigen Befehl ohne weitere Eingaben erzeugen; ein zweiter Lauf meldet `UNVERÄNDERT`. Die bisherigen 14 eingecheckten Abbilder bleiben gleich: Ein Test ohne VICE belegt, dass keines eine weitere Signatur hat (gleiche Scrub-Bereiche), und `leer` und `geloescht` melden beim Neubau `UNVERÄNDERT`.
- **SC-004**: Die eingecheckten Dateien eines neuen Szenarios sind höchstens 1 MiB groß.
- **SC-005**: Die Testsuite wird durch die neuen Abbilder um höchstens 10 Sekunden langsamer.
- **SC-006**: Die beiden zugehörigen offenen Punkte in `docs/OFFENE_PUNKTE.md` sind abgehakt.

## Assumptions

- VICE 3.9, ROMs, HD-System-Disk und der Patch von HD-Tools sind wie für Spec 021–024 eingerichtet.
- Das zusammengesetzte Abbild entsteht nicht durch eine Bedienfolge am C64. Es bildet aber ab, was nach einem gelungenen Einbau ohne Löschen (z. B. mit anderer Software oder einer HD, die vorher anders genutzt wurde) auf der Platte stünde. HD-DOS wertet es in VICE ohne Änderung aus (Vorversuch R4).
- Die Anwendung liest keine Partitionsinhalte. Geprüft werden nur Signatur, Konfigurationsblock, Laufwerkstabelle und Partitionstabelle.
- Mehrere Laufwerke (LUNs) werden mit mehreren Installationen nicht kombiniert; ein Szenario mit beidem ist nicht Teil dieses Features.
- Gepackte Abbilder, Community-Abbilder und eine Anzeige gelöschter Partitionen gehören nicht zu diesem Feature.
