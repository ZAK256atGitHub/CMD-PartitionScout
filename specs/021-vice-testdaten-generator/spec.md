# Feature Specification: Testdaten-Generator mit VICE

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-15

**Status**: Implemented

**Input**: User description: "Testdaten-Generator `tools/vice_testdata/`: echte DHD-Abbilder über VICE mit CMD-HD-DOS/HD-Tools erzeugen, Sollwerte vom C64-Bildschirm (`LOAD"$=P",8` + `LIST`) als `expected.json`, Ablage als `test_data/real/<szenario>.dhd.xz` mit Manifest und genulltem HD-DOS-Code, pytest-Fixture entpackt nach `tmp_path` und löst die bisherigen `pytest.skip`-Stellen ab, Erzeugung nur manuell per CLI (`python -m tools.vice_testdata build <szenario>|--all`), Szenarien als TOML."

Hintergrund und Ergebnisse der Vorversuche: `docs/OFFENE_PUNKTE.md`, Punkt „Reale Testdaten über VICE erzeugen“.

## Abgelöst oder geändert durch

Spätere Specs haben einzelne Anforderungen dieser Spec abgelöst oder geändert. Der ursprüngliche Text unten bleibt unverändert stehen; es gilt die hier genannte neue Anforderung. Abgleich mit Code und Tests: `docs/SPEC_ABDECKUNG.md` (Stand 17.12.2026).

| Anforderung | Ursprünglich (kurz) | Abgelöst oder geändert durch | Was jetzt gilt |
|---|---|---|---|
| FR-027a | Test von `scrub` an einer Kopie von `drive56.dhd` | [Spec 024](../024-vice-mehrere-luns/spec.md) FR-008; Aufräumen am 16.12.2026 (`docs/OFFENE_PUNKTE.md`) | Geprüft an einer Kopie des Satzes `luns_grenze` (DHD- und LUN-Dateien). |
| FR-032 | `drive56`-Tests vorerst übersprungen | [Spec 024](../024-vice-mehrere-luns/spec.md) FR-014, SC-002 | Die Tests nutzen den Nachbau `viele_luns`; kein Test wird mehr übersprungen. |
| SC-005 | alle Abbilder zusammen höchstens 1 MB, Entpacken höchstens 5 s | [Spec 023](../023-vice-groessen-startversatz/spec.md) SC-005; [Spec 024](../024-vice-mehrere-luns/spec.md) SC-005 | Grenzen je Szenario statt einer Gesamtgrenze: höchstens 1 MiB, Sätze mit LUN-Dateien höchstens 2 MiB, jede Datei höchstens 1 MiB. Gesamtgröße und Entpackzeit werden nicht mehr begrenzt. |

## Clarifications

### Session 2026-12-15

- Q: Welche Szenarien gehören in die erste Version? → A: Nur die Grundlagen: leere Platte (nur Systempartition), alle Partitionstypen, volle Partitionstabelle. Gelöschte Partitionen und Lücken, verschiedene Plattengrößen, Startversatz X ≠ 0 sowie mehrere LUNs/IDs mit dem Löschfehler über mehrere SCSI-Laufwerke folgen später als eigene Features.
- Q: Welche weiteren Ideen gehören dazu? → A: Das Scrub-Werkzeug für Community-Abbilder gehört dazu. Das Gegenprüfen der synthetischen Fixtures in VICE und Mutationstests mit beschädigten Abbildern folgen später als eigene Features.
- Q: Wie wird der Mausklick für den Konfigurationsmodus abgesichert? → A: VICE läuft mit eigenem Konfigurationsordner, der die Fenstergröße festlegt; die Klickpunkte sind einstellbar. Nach dem Klick prüft der Ablauf, ob HD-Tools den Konfigurationsmodus annimmt; schlägt das fehl, bricht er mit einem Bildschirmfoto ab.
- Q: Wie werden die übersprungenen Tests abgelöst? → A: Die Tests prüfen dieselben Sachverhalte an erzeugten Abbildern; die lokale Datei `test_data/empty_x64sc_.dhd` wird nicht mehr gebraucht.
- Q: Was geschieht mit den `drive56`-Tests, die mehrere LUNs brauchen? → A: Ihre Skips bleiben vorerst bestehen und fallen mit dem späteren LUN-Szenario weg (offener Punkt).

### Session 2026-12-15 (speckit-clarify)

- Q: Wie entsteht das Abbild, in dem eine Partition über das Dateiende hinausreicht? → A: Durch ein eigenes viertes Szenario „hinter Dateiende“, das nur für diesen Sachverhalt da ist.
- Q: Muss ein erneutes Erzeugen desselben Szenarios ein byte-identisches gescrubbtes Abbild liefern? → A: Ja, bei gleicher VICE-Version und gleicher Szenariodatei. Das Werkzeug meldet jede Abweichung von der vorhandenen Fassung.
- Q: Werden in diesem Feature schon gescrubbte Community-Abbilder eingecheckt? → A: Nein. Das Feature liefert nur das Scrub-Werkzeug, getestet an einer Kopie von `test_data/drive56.dhd`. Ablage und Einchecken von Community-Abbildern folgen mit dem offenen Punkt „Echte CMD-HD-Abbilder aus der Community erfragen“.
- Q: Was prüfen die Tests an echten Abbildern über die Partitionsliste hinaus? → A: Signatur, Konfigurationsblock und Laufwerkstabelle müssen erkannt werden. Das Analyse-Log darf keine Fehler enthalten und nur die Hinweise, die das Szenario erwartet (z. B. „reicht über das Dateiende“).

## User Scenarios & Testing *(mandatory)*

Akteure: der **Entwickler**, der Abbilder erzeugt und eincheckt, und die **Testsuite**, die die eingecheckten Abbilder verwendet (lokal und in CI, ohne VICE).

### User Story 1 - Ein Szenario als echtes Abbild erzeugen (Priority: P1)

Als Entwickler möchte ich mit einem einzigen Befehl ein Szenario erzeugen: Das Werkzeug startet VICE ohne sichtbares Fenster, installiert CMD-HD-DOS, legt mit HD-Tools die Partitionen des Szenarios an und holt die Sollwerte vom C64-Bildschirm. Am Ende liegen ein komprimiertes Abbild, die Sollwerte und ein Manifesteintrag unter `test_data/real/`. So erhalte ich Testdaten, deren Strukturen echtes HD-DOS geschrieben hat und nicht unser eigenes Formatverständnis.

**Why this priority**: Kern des Features. Ohne erzeugte Abbilder gibt es nichts zu prüfen.

**Independent Test**: Mit eingerichteten Voraussetzungen `python -m tools.vice_testdata build leer` aufrufen. Danach liegen `test_data/real/leer.dhd.xz` und `test_data/real/leer.expected.json` vor, und das Manifest enthält einen Eintrag für „leer“. Die Sollwerte nennen genau eine Partition `0 "SYSTEM"` vom Typ Systempartition. Kein VICE- oder Xvfb-Prozess läuft danach weiter.

**Acceptance Scenarios**:

1. **Given** alle Voraussetzungen sind eingerichtet (VICE, ROMs, HD-System-Disk, virtueller X-Server), **When** der Entwickler `build <szenario>` aufruft, **Then** erzeugt das Werkzeug ohne weitere Eingaben das Abbild, die Sollwerte und den Manifesteintrag dieses Szenarios und meldet am Ende die erzeugten Dateien mit Größe.
2. **Given** der Entwickler ruft `build --all` auf, **When** das Werkzeug läuft, **Then** erzeugt es alle Szenarien aus `scenarios/` nacheinander und meldet je Szenario Erfolg oder Fehlschlag. Ein fehlgeschlagenes Szenario hält die übrigen nicht auf, und der Exit-Code ist ungleich 0, sobald eines fehlschlägt.
3. **Given** ein Szenario wird erzeugt, **When** ein Schritt (HD-DOS installieren, Partition anlegen, Sollwerte lesen) läuft, **Then** startet jeder Schritt ein frisches VICE mit dem bis dahin erzeugten Abbild, weil ein Laufwerks-Reset über den Monitor die HD nicht neu bootet.
4. **Given** ein Szenario ist fertig, **When** das Werkzeug die Sollwerte liest, **Then** stammen sie von der Partitionsliste, die `LOAD"$=P",8` in den C64 geladen hat; `LIST` dient zum Abgleich. Das Abbild wird dafür nicht mit dem Parser der Anwendung gelesen.
5. **Given** ein Szenario wird erneut erzeugt, **When** der Lauf erfolgreich endet, **Then** ersetzt es die bisherigen Dateien dieses Szenarios. Bei einem Fehlschlag bleiben die bisherigen Dateien unverändert.

---

### User Story 2 - Tests laufen mit echten Abbildern statt mit Skips (Priority: P1)

Als Entwickler möchte ich, dass die Testsuite die eingecheckten Abbilder automatisch entpackt und die Auswertung der Anwendung mit den Sollwerten vom C64 vergleicht. So laufen die Tests überall ohne Skips, auch in CI und ohne VICE.

**Why this priority**: Erst die Tests bringen den Nutzen, nämlich eine unabhängige Prüfung des Parsers. Gleichzeitig entfallen die Skips für `empty_x64sc_.dhd`.

**Independent Test**: In einem frischen Klon ohne lokale Testdateien `pytest` ausführen. Die Tests zu echten Abbildern laufen und bestehen, und keiner von ihnen wird übersprungen. Ausgenommen sind die `drive56`-Tests, die vorerst übersprungen bleiben.

**Acceptance Scenarios**:

1. **Given** ein eingechecktes Szenario, **When** ein Test es anfordert, **Then** entpackt eine gemeinsame Test-Hilfe das Abbild in ein temporäres Testverzeichnis und stellt Pfad und Sollwerte bereit. Der Arbeitsbaum bleibt unverändert.
2. **Given** jedes eingecheckte Szenario, **When** die Testsuite läuft, **Then** stimmt für jede Partition die Auswertung der Anwendung in Nummer, Name und Typ mit den Sollwerten überein. Anzahl und Reihenfolge der Partitionen stimmen ebenfalls überein.
3. **Given** die bisher übersprungenen Tests für `empty_x64sc_.dhd` (Partitionsliste, letzte Partition hinter dem Dateiende, gekürzter Bereich „nicht gespeichert“, Konfigurationsblock mit Endmarke und Geräteadresse), **When** die Testsuite läuft, **Then** prüfen gleichwertige Tests dieselben Sachverhalte an erzeugten Abbildern, ohne Skip.
4. **Given** VICE ist auf dem Testrechner nicht installiert, **When** die Testsuite läuft, **Then** startet kein Test VICE, und kein Test hängt von VICE oder von Dateien außerhalb des Repos ab.

---

### User Story 3 - Kein HD-DOS-Code im Repository (Priority: P1)

Als Entwickler möchte ich, dass jedes eingecheckte Abbild keinen urheberrechtlich geschützten HD-DOS-Code von CMD mehr enthält. Das Werkzeug soll das selbst sicherstellen und belegen, damit ich das Projekt später veröffentlichen kann.

**Why this priority**: Ohne genullten HD-DOS-Code darf kein Abbild eingecheckt werden. Dieser Schritt ist Voraussetzung für Story 2.

**Independent Test**: Nach `build leer` das entpackte Abbild untersuchen. Die im Manifest genannten genullten Bereiche enthalten nur Nullbytes. Die Anwendung findet trotzdem dieselbe Signatur, denselben Konfigurationsblock und dieselbe Partitionstabelle wie im ungescrubbten Abbild.

**Acceptance Scenarios**:

1. **Given** ein frisch erzeugtes Abbild, **When** das Werkzeug es für das Einchecken vorbereitet, **Then** nullt es den Bereich der Systempartition, in dem HD-DOS und die GEOS-Treiber liegen. Alle Strukturen, die die Anwendung liest, bleiben erhalten: Signatur, Konfigurationsblock mit Laufwerkstabelle und Partitionstabelle.
2. **Given** ein gescrubbtes Abbild, **When** das Werkzeug es prüft, **Then** liefert die Auswertung der Anwendung dasselbe Ergebnis wie auf dem ungescrubbten Abbild (Signatur, Konfigurationsblock, Laufwerkstabelle, Partitionen). Weicht das Ergebnis ab, bricht das Werkzeug ab und schreibt nichts nach `test_data/real/`.
3. **Given** das Manifest, **When** ein Szenario eingetragen wird, **Then** stehen darin der Szenarioname, die VICE-Version, das Erzeugungsdatum, die Prüfsummen (SHA-256) des rohen und des gescrubbten Abbilds sowie die genullten Bereiche.
4. **Given** die Testsuite, **When** sie läuft, **Then** prüft ein Test für jedes eingecheckte Abbild, dass die Prüfsumme zum Manifest passt und alle genullten Bereiche nur Nullbytes enthalten. Ein versehentlich eingechecktes Rohabbild fällt so auf.

---

### User Story 4 - Community-Abbilder scrubben (Priority: P2)

Als Entwickler möchte ich echte CMD-HD-Abbilder aus der Community (z. B. Forum64) so aufbereiten, dass nur die Strukturen übrig bleiben. Dateiinhalte, Verzeichnisse und HD-DOS-Code werden genullt. So kann ich die Abbilder als Testdaten verwenden, ohne fremde Daten oder geschützten Code weiterzugeben.

**Why this priority**: Ergänzt die erzeugten Abbilder um Daten aus echtem Gebrauch. Der Generator funktioniert auch ohne diese Story.

**Independent Test**: `python -m tools.vice_testdata scrub <quelle.dhd> <zielordner>` auf eine Kopie von `test_data/drive56.dhd` anwenden. Die Quelle bleibt byte-identisch. Das Ziel ist gleich groß, die Anwendung zeigt dort dieselben Partitionen und dieselbe Laufwerkstabelle wie in der Quelle, und außerhalb der Strukturen enthält das Ziel nur Nullbytes. Ein Bericht nennt die genullten Bereiche.

**Acceptance Scenarios**:

1. **Given** ein Community-Abbild mit zugehörigen LUN-Dateien, **When** der Entwickler `scrub` aufruft, **Then** schreibt das Werkzeug gescrubbte Kopien aller Dateien des Satzes in den Zielordner. Die Dateinamen und Dateigrößen bleiben gleich, die Quelldateien bleiben unverändert.
2. **Given** das gescrubbte Ergebnis, **When** die Anwendung es öffnet, **Then** zeigt sie dieselben Datenträger, dieselbe Laufwerkstabelle und dieselben Partitionen (Nummer, Name, Typ, Start, Größe) wie bei der Quelle.
3. **Given** der Scrub-Lauf, **When** er endet, **Then** gibt er einen Bericht aus: welche Bereiche erhalten blieben, welche genullt wurden, Prüfsummen vorher und nachher. Optional legt er eine komprimierte Fassung an.
4. **Given** eine Datei, in der die Anwendung keine CMD-HD-Signatur findet, **When** `scrub` aufgerufen wird, **Then** bricht das Werkzeug mit einer verständlichen Meldung ab und schreibt nichts, weil es sonst die Strukturen nicht sicher erkennen kann.

---

### User Story 5 - Werkzeug einrichten und verstehen (Priority: P3)

Als Entwickler, der das veröffentlichte Projekt klont, möchte ich in einer README nachlesen, was ich für die Erzeugung brauche und wie ich sie aufrufe. Fehlende Voraussetzungen soll mir das Werkzeug klar benennen.

**Why this priority**: Das Werkzeug wird mitveröffentlicht. Ohne Anleitung ist es für andere nicht nutzbar, für die Tests selbst ist die Anleitung aber nicht nötig.

**Independent Test**: Den Pfad zur HD-System-Disk in der Einstellungsdatei auf eine nicht vorhandene Datei setzen und `build leer` aufrufen. Das Werkzeug meldet vor dem Start von VICE, welche Datei fehlt und wo sie eingetragen wird, und endet mit einem Exit-Code ungleich 0.

**Acceptance Scenarios**:

1. **Given** die README unter `tools/vice_testdata/`, **When** ein Entwickler sie liest, **Then** findet er die Voraussetzungen (VICE-Version, benötigte ROM-Dateien mit Standardnamen, HD-System-Disk mit HD-DOS und HD-Tools, virtueller X-Server, Bibliotheken für Bildschirmfoto und Mausklick), die Einstellungsdatei mit allen Schlüsseln, die Befehle `build` und `scrub`, das Format der Szenariodateien und die bekannten Stolpersteine.
2. **Given** eine Voraussetzung fehlt (Programm, ROM, System-Disk, Einstellungsdatei, X-Server-Programm), **When** `build` aufgerufen wird, **Then** prüft das Werkzeug alle Voraussetzungen vor dem ersten VICE-Start und nennt jede fehlende einzeln.
3. **Given** die Pfade, **When** das Werkzeug sie bestimmt, **Then** liest es sie aus der Einstellungsdatei außerhalb des Repos (`~/.config/cmd-partitionscout/vice_testdata.toml`). Umgebungsvariablen haben Vorrang vor der Datei. Im Repo stehen keine persönlichen Pfade.

---

### Edge Cases

- **Zeitüberschreitung beim Warten auf eine Bildschirmausgabe** (z. B. HD-Tools zeigt eine unerwartete Meldung): Das Werkzeug bricht den Schritt ab, gibt den zuletzt gelesenen Bildschirminhalt als Text aus und speichert ein Bildschirmfoto in einem Diagnoseordner außerhalb von `test_data/`.
- **Konfigurationsmodus wird nicht angenommen** (Klick hat das Menü verfehlt, HD-Tools meldet „HD IS NOT SET FOR RE-CONFIGURATION“): Abbruch mit Bildschirmfoto vor und nach dem Klick und dem Hinweis, die Klickpunkte in der Einstellungsdatei zu prüfen.
- **Aufräumen nach Fehlern**: Auch nach Abbruch, Ausnahme oder Strg+C beendet das Werkzeug alle von ihm gestarteten VICE- und Xvfb-Prozesse, zuerst regulär über den Monitor, notfalls gezielt über die Prozessnummer. Fremde Prozesse beendet es nicht.
- **Gerät 30 wird nie abgefragt**, weil eine Abfrage darauf den Bus blockiert. Die HD wird immer über ihre Laufwerksnummer angesprochen.
- **Volle Partitionstabelle**: Die Ausgabe von `$=P` ist länger als ein Bildschirm. Die Sollwerte müssen trotzdem alle Partitionen vollständig und in der richtigen Reihenfolge enthalten.
- **Partition hinter dem Dateiende**: Das Abbild wächst nur dort, wo VICE schreibt. Reicht eine angelegte Partition über das Dateiende hinaus, ist das ein gewollter Sachverhalt (wie bei `empty_x64sc_.dhd`). Das Werkzeug füllt die Datei nicht auf.
- **Abweichende VICE-Version**: Das Werkzeug erzeugt trotzdem, warnt aber und vermerkt die Version im Manifest.
- **Ungültige Szenariodatei** (unbekannter Partitionstyp, doppelte Nummer, Nummer außerhalb 1–254, Größe nicht erlaubt): Das Werkzeug meldet den Fehler mit Datei und Feld, bevor VICE startet.
- **Sollwerte und Szenario weichen voneinander ab** (z. B. HD-Tools hat einen Namen gekürzt oder eine Größe gerundet): Das Werkzeug meldet die Abweichung. Die Sollwerte vom C64 gelten, die Abweichung steht im Manifest.
- **Ungescrubbtes Abbild** liegt nie unter `test_data/`. Rohabbilder bleiben nur in einem lokalen Arbeitsordner außerhalb des Repos.
- **Neuaufbau weicht ab**: Ein erneutes Erzeugen ergibt bei gleicher VICE-Version ein anderes gescrubbtes Abbild, etwa weil HD-DOS einen Zeitstempel schreibt. Das Werkzeug warnt mit den abweichenden Byte-Bereichen (FR-025a). Ein solcher Bereich ist entweder ein Fehler des Ablaufs oder muss beim Scrubben genullt werden.
- **Scrub auf ein bereits gescrubbtes Abbild**: Das Ergebnis ist identisch mit der Eingabe.

## Requirements *(mandatory)*

### Functional Requirements

**Rahmen**

- **FR-001**: Das Werkzeug MUST als eigenes Paket unter `tools/vice_testdata/` liegen, nicht unter `src/`, und nicht mit der Anwendung ausgeliefert werden. Es MUST nur Mittel verwenden, die ohne zusätzliche Python-Pakete verfügbar sind.
- **FR-002**: Das Werkzeug MUST über `python -m tools.vice_testdata` mit den Befehlen `build <szenario>`, `build --all` und `scrub <quelle> <ziel>` aufrufbar sein. Ohne Argumente oder mit `--help` zeigt es eine Hilfe.
- **FR-003**: Die Erzeugung MUST nur manuell laufen. Keine Testsuite und kein CI-Lauf darf VICE starten.
- **FR-004**: Pfade zu VICE, ROMs und HD-System-Disk MUST aus der Einstellungsdatei `~/.config/cmd-partitionscout/vice_testdata.toml` kommen und durch Umgebungsvariablen überschreibbar sein. ROMs und System-Disk MUST außerhalb des Repos bleiben.
- **FR-005**: Vor dem ersten VICE-Start MUST das Werkzeug alle Voraussetzungen prüfen und jede fehlende einzeln mit Pfad und Abhilfe melden.

**Szenarien**

- **FR-006**: Jedes Szenario MUST als eigene Datei in `tools/vice_testdata/scenarios/` beschrieben sein. Die Datei enthält den Namen, eine Beschreibung, die Größe der Ausgangsdatei und die anzulegenden Partitionen (Nummer, Name, Typ, bei Native die Größe) in der Reihenfolge des Anlegens. Dazu kommen die Hinweise, die die Anwendung bei diesem Szenario zeigen soll (leer, wenn keine erwartet werden).
- **FR-007**: Die erste Version MUST diese Szenarien mitbringen:
  - **leer** (`leer`): nur HD-DOS installiert, nur die Systempartition.
  - **alle Typen** (`alle_typen`): je eine Partition jedes in HD-Tools anlegbaren Typs (Native, 1541, 1571, 1581, 1581 CP/M, Druckpuffer, Fremdformat); die Reihenfolge des Anlegens weicht von der Nummernfolge ab.
  - **volle Tabelle** (`volle_tabelle`): alle 254 Partitionsnummern belegt.
  - **hinter Dateiende** (`hinter_dateiende`): eine kleine Ausgangsdatei, deren zuletzt angelegte Partition über das Dateiende hinausreicht.
- **FR-008**: Das Szenario „hinter Dateiende“ MUST die bisher übersprungenen Tests zu `empty_x64sc_.dhd` gleichwertig ersetzen können. Nach dem Erzeugen MUST das Werkzeug prüfen, dass die zuletzt angelegte Partition tatsächlich über das Dateiende hinausreicht. Ist das nicht der Fall, bricht es ab, ohne etwas abzulegen.
- **FR-009**: Das Werkzeug MUST jede Szenariodatei vor dem VICE-Start prüfen und Fehler mit Datei und Feld melden.

**Ablauf in VICE**

- **FR-010**: Das Werkzeug MUST VICE ohne sichtbares Fenster in einem eigenen virtuellen X-Server betreiben, mit eigenem Konfigurationsordner, damit die VICE-Einstellungen des Benutzers unberührt bleiben, und im Warp-Modus.
- **FR-011**: Das Werkzeug MUST HD-DOS von der HD-System-Disk auf eine leere Ausgangsdatei installieren (`create sys`) und dabei alle Rückfragen mit den Vorgabewerten beantworten.
- **FR-012**: Das Werkzeug MUST Partitionen mit HD-Tools von der System-Disk anlegen. Den dafür nötigen Konfigurationsmodus MUST es über das Menü der Statusleiste per simuliertem Mausklick aktivieren.
- **FR-013**: Die Fenstergröße von VICE MUST über den eigenen Konfigurationsordner festgelegt sein. Die Klickpunkte MUST in der Einstellungsdatei änderbar sein und Vorgabewerte haben.
- **FR-014**: Nach dem Klick MUST das Werkzeug prüfen, ob HD-Tools den Konfigurationsmodus annimmt. Wenn nicht, MUST es abbrechen und Bildschirmfotos vor und nach dem Klick im Diagnoseordner ablegen.
- **FR-015**: Jeder Schritt (Installation, Anlegen, Auslesen) MUST mit einem frisch gestarteten VICE laufen. Das Werkzeug MUST die HD nur über ihre Laufwerksnummer ansprechen, nie über Gerät 30.
- **FR-016**: Das Werkzeug MUST auf Bildschirmausgaben warten, statt feste Wartezeiten zu verwenden. Jede Wartestelle hat eine Zeitgrenze. Bei Überschreitung MUST es den Bildschirminhalt als Text ausgeben und ein Bildschirmfoto ablegen.
- **FR-017**: Das Werkzeug MUST jedes von ihm gestartete VICE regulär über den Monitor beenden und danach alle von ihm gestarteten Prozesse (VICE, Xvfb) gezielt aufräumen, auch nach Fehlern und Abbruch durch den Benutzer.

**Sollwerte**

- **FR-018**: Die Sollwerte MUST von der Partitionsliste stammen, die der emulierte C64 mit `LOAD"$=P",8` von HD-DOS lädt. Gelesen wird sie aus dem C64-Speicher, nicht durch den Parser der Anwendung. Die Ausgabe von `LIST` auf dem Bildschirm dient zum Abgleich. Die Sollwerte werden je Szenario als `test_data/real/<szenario>.expected.json` gespeichert werden: je Partition Nummer, Name und Typ in der Reihenfolge der Ausgabe, dazu die Statusmeldung des Laufwerks (z. B. `73, CMD HD DOS V1.92`).
- **FR-019**: Die Sollwerte MUST alle Partitionen vollständig enthalten, auch wenn die Ausgabe länger als ein Bildschirm ist.
- **FR-020**: Werte, die nicht vom C64 kommen, sondern aus der Szenariodatei (z. B. angeforderte Größe, erwartete Hinweise), MUST in `expected.json` getrennt von den C64-Werten stehen und als solche erkennbar sein.

**Ablage und Scrubben**

- **FR-021**: Je Szenario MUST das gescrubbte Abbild als `test_data/real/<szenario>.dhd.xz` abgelegt werden. Ein gemeinsames Manifest in `test_data/real/` MUST je Szenario Name, VICE-Version, Erzeugungsdatum, SHA-256 des rohen und des gescrubbten Abbilds, die genullten Bereiche und etwaige Abweichungen zwischen Szenario und Sollwerten enthalten.
- **FR-022**: Vor der Ablage MUST das Werkzeug den HD-DOS-Code und die GEOS-Treiber in der Systempartition nullen. Signatur, Konfigurationsblock, Laufwerkstabelle und Partitionstabelle bleiben erhalten.
- **FR-023**: Nach dem Scrubben MUST das Werkzeug die Auswertung der Anwendung auf das rohe und auf das gescrubbte Abbild anwenden. Sind die Ergebnisse nicht gleich, bricht es ab, ohne etwas abzulegen.
- **FR-024**: Ein Rohabbild MUST nie unter `test_data/` abgelegt werden. Rohabbilder und Diagnosedateien liegen in einem lokalen Arbeitsordner außerhalb des Repos.
- **FR-025**: Die Dateien eines Szenarios MUST erst nach erfolgreichem Abschluss aller Schritte ersetzt werden. Bei einem Fehlschlag bleiben die bisherigen Dateien unverändert.
- **FR-025a**: Bei gleicher VICE-Version und unveränderter Szenariodatei MUST ein erneutes Erzeugen ein byte-identisches gescrubbtes Abbild und identische Sollwerte liefern. Ist das Ergebnis identisch, bleibt der Manifesteintrag unverändert, einschließlich des Erzeugungsdatums, damit kein unnötiger Diff entsteht. Weicht das gescrubbte Abbild von der vorhandenen Fassung ab, MUST das Werkzeug eine Warnung mit den abweichenden Byte-Bereichen ausgeben und die Abweichung im Manifest vermerken.
- **FR-026**: `scrub <quelle> <ziel>` MUST für ein Community-Abbild und alle zugehörigen LUN-Dateien gescrubbte Kopien gleicher Größe und gleichen Namens im Zielordner anlegen. Erhalten bleiben nur die Strukturen, die die Anwendung liest. HD-DOS-Code, Verzeichnisse und Dateiinhalte aller Partitionen werden genullt. Die Quelle bleibt unverändert.
- **FR-027**: `scrub` MUST abbrechen, ohne etwas zu schreiben, wenn keine CMD-HD-Signatur gefunden wird oder das Ziel die Quelle überschreiben würde. Am Ende MUST es einen Bericht mit erhaltenen und genullten Bereichen sowie Prüfsummen ausgeben.
- **FR-027a**: Ein automatischer Test MUST `scrub` an einer Kopie von `test_data/drive56.dhd` prüfen: Die Quelle bleibt unverändert, die Auswertung der Anwendung ist vorher und nachher gleich, und außerhalb der Strukturen stehen nur Nullbytes. Dieser Test braucht kein VICE.

**Tests**

- **FR-028**: Eine gemeinsame Test-Hilfe MUST eingecheckte Szenarien in ein temporäres Testverzeichnis entpacken und Pfad und Sollwerte bereitstellen. Der Arbeitsbaum wird dabei nicht verändert.
- **FR-029**: Für jedes eingecheckte Szenario MUST ein Test die Partitionen der Anwendung mit den Sollwerten vergleichen (Anzahl, Reihenfolge, Nummer, Name, Typ).
- **FR-029a**: Für jedes eingecheckte Szenario MUST ein Test außerdem prüfen, dass die Anwendung Signatur, Konfigurationsblock und Laufwerkstabelle erkennt und dass das Analyse-Log keinen Eintrag der Stufe „Fehler“ enthält. Die Zahl der Einträge der Stufe „Hinweis“ (Hauptschritte und Einzeleinträge) MUST gleich der Zahl der erwarteten Hinweise sein. Jeder erwartete Hinweis MUST als Teiltext in genau einem dieser Einträge vorkommen, und jeder Eintrag MUST genau einem erwarteten Hinweis zugeordnet sein (eins zu eins).
- **FR-030**: Ein Test MUST für jedes eingecheckte Abbild prüfen, dass die SHA-256 zum Manifest passt und die genullten Bereiche nur Nullbytes enthalten.
- **FR-031**: Alle Tests, die bisher wegen fehlender `test_data/empty_x64sc_.dhd` übersprungen werden (in `tests/test_main_window.py`, `tests/test_dev_block.py`, `tests/test_disk_set.py`, `tests/test_partition_table.py` und `tests/test_analysis_log.py`), MUST durch gleichwertige Tests an erzeugten Szenarien ersetzt werden, ohne Skip. Der Eintrag für `empty_x64sc_.dhd` in `.gitignore` und die zugehörigen Hinweise entfallen.
- **FR-032**: Die Tests zu `test_data/drive56/` bleiben vorerst übersprungen. Für ihre Ablösung durch ein LUN-Szenario MUST ein offener Punkt in `docs/OFFENE_PUNKTE.md` eingetragen werden.

**Dokumentation**

- **FR-033**: `tools/vice_testdata/README.md` MUST Voraussetzungen, Einstellungsdatei, Befehle, Szenarioformat, Ablageformat, Vorgehen beim Scrubben und die bekannten Stolpersteine beschreiben: Konfigurationsmodus nur über das Menü, kein Gerät 30, kein Laufwerks-Reset über den Monitor, Tastenkürzel-Datei nur ohne `-default`, Aufräumen nach `kill`.
- **FR-034**: `docs/OFFENE_PUNKTE.md` MUST nach der Umsetzung aktualisiert werden. Die erledigten Teile werden abgehakt, und die zurückgestellten Szenarien und Ideen (gelöschte Partitionen und Lücken, Plattengrößen, Startversatz, mehrere LUNs mit Löschfehler, Gegenprüfung synthetischer Fixtures, Mutationstests) bleiben als offene Punkte stehen.

**Analyse-Log**

- **FR-035**: Das Feature ändert die Auswertung der Anwendung nicht. Das Analyse-Log (`analysis_log.py`, Spec 017) bleibt deshalb unverändert. Die Tests an echten Abbildern lesen es nur (FR-029a). Neue Erkenntnisse aus echten Abbildern, die eine Änderung der Auswertung erfordern, werden als eigener Bugfix bzw. eigenes Feature behandelt, jeweils mit Nachziehen des Analyse-Logs.

### Key Entities *(include if feature involves data)*

- **Szenario**: Name, Beschreibung, Größe der Ausgangsdatei, geordnete Liste anzulegender Partitionen (Nummer, Name, Typ, Größe) und erwartete Hinweise. Liegt als Datei im Werkzeug.
- **Erzeugtes Abbild**: das gescrubbte, komprimierte DHD-Abbild eines Szenarios unter `test_data/real/`.
- **Sollwerte** (`expected.json`): vom C64 gelesene Partitionsliste (Nummer, Name, Typ) und Laufwerksstatus, getrennt davon die Werte aus dem Szenario (angeforderte Größen, erwartete Hinweise).
- **Manifest**: ein Eintrag je Szenario mit Herkunft (VICE-Version, Datum), Prüfsummen roh und gescrubbt, genullten Bereichen und Abweichungen.
- **Scrub-Bericht**: erhaltene und genullte Bereiche je Datei sowie Prüfsummen vorher und nachher.
- **Einstellungen**: lokale Pfade (VICE, ROMs, System-Disk, Arbeitsordner) und Klickpunkte. Liegen außerhalb des Repos und sind durch Umgebungsvariablen überschreibbar.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Mit eingerichteten Voraussetzungen erzeugt `build --all` alle vier Szenarien der ersten Version ohne manuellen Eingriff in höchstens 10 Minuten.
- **SC-002**: In einem frischen Klon ohne lokale Testdateien und ohne VICE laufen alle Tests zu echten Abbildern durch, und kein Test ist wegen `empty_x64sc_.dhd` übersprungen. Übersprungen sind nur die `drive56`-Tests und, nur unter Python 3.10, der eine Test, der die Szenariodateien des Werkzeugs lädt.
- **SC-003**: Für 100 % der eingecheckten Szenarien stimmen Anzahl, Reihenfolge, Nummer, Name und Typ der Partitionen der Anwendung mit den Sollwerten vom C64 überein. Das Analyse-Log enthält keine Fehler und genau die im Szenario erwarteten Hinweise.
- **SC-004**: In 100 % der eingecheckten Abbilder enthalten die im Manifest genannten HD-DOS-Bereiche nur Nullbytes, und die Prüfsummen passen zum Manifest (automatischer Test).
- **SC-005**: Alle eingecheckten Abbilder zusammen sind komprimiert höchstens 1 MB groß, und das Entpacken verlängert die Testsuite um höchstens 5 Sekunden.
- **SC-006**: Nach jedem `build`-Lauf, ob erfolgreich, fehlgeschlagen oder abgebrochen, läuft kein vom Werkzeug gestarteter VICE- oder Xvfb-Prozess mehr.
- **SC-007**: Schlägt der Klick in den Konfigurationsmodus fehl, erkennt das Werkzeug das in 100 % der Fälle und bricht mit Bildschirmfoto ab. Es legt kein Abbild ab, dem die Partitionen fehlen.
- **SC-008**: Ein gescrubbtes Community-Abbild zeigt in der Anwendung dieselben Datenträger und Partitionen wie die Quelle, und außerhalb der erhaltenen Strukturen enthält es nur Nullbytes.
- **SC-009**: Ein Entwickler mit installiertem VICE, ROMs und System-Disk kann allein anhand der README innerhalb von 30 Minuten sein erstes Szenario erzeugen.
- **SC-010**: Zwei Läufe von `build --all` hintereinander mit gleicher VICE-Version hinterlassen keine Änderung in `test_data/real/`.

## Assumptions

- Referenzumgebung ist VICE 3.9 (x64sc) unter Linux mit virtuellem X-Server (Xvfb). Andere Systeme und Versionen werden nicht unterstützt, nur gewarnt. Die Klickpunkte gelten für die festgelegte Fenstergröße.
- Als HD-System-Disk dient die vorhandene hdutils-Disk mit HD-DOS 1.92 und HD-Tools 1.12. Das CMD-HD-Boot-ROM ist v2.80.
- Die Sollwerte vom C64 umfassen Nummer, Name und Typ. Startblock und Größe zeigt `$=P` nicht. Diese Werte prüfen die Tests weiterhin über Sachverhalte wie „Partition hinter dem Dateiende“ und über die Werte aus der Szenariodatei.
- Die genullten Bereiche werden aus dem Aufbau der Systempartition bestimmt, wie ihn `create sys` und `rewrite dos` schreiben. Die Signatur bei `$05F0` enthält einige Bytes Maschinencode. Sie bleibt als Kennung erhalten, weil die Anwendung sie sucht.
- Ob die verbleibenden Strukturen urheberrechtlich unbedenklich sind, klärt der offene Punkt „Lizenzlage klären“ vor der Veröffentlichung. Dieses Feature setzt nur das Nullen um.
- Die Lizenzdatei für Projekt und Werkzeug ist ein eigener offener Punkt und nicht Teil dieses Features.
- Die Prototypen aus dem Vorversuch (`~/.local/share/cmd-partitionscout/spike-vice/`) dienen nur als Vorlage für das Verständnis und werden nicht übernommen.
- Rohabbilder und Diagnosedateien liegen in einem Arbeitsordner unter `~/.local/share/cmd-partitionscout/` (einstellbar).

## Out of Scope

- Szenarien mit gelöschten Partitionen und Lücken, verschiedenen Plattengrößen, Startversatz X ≠ 0 sowie mehreren LUNs/IDs einschließlich des Löschfehlers über mehrere SCSI-Laufwerke (spätere Features)
- Gegenprüfung der synthetischen Fixtures aus `tests/lun_fixtures.py` in VICE (späteres Feature)
- Mutationstests mit beschädigten Abbildern und Prüfung der Analyse-Log-Abdeckung (späteres Feature)
- Ablösung der `drive56`-Skips (mit dem LUN-Szenario)
- Einchecken gescrubbter Community-Abbilder samt eigener Ablage und eigenem Manifest (mit dem offenen Punkt „Echte CMD-HD-Abbilder aus der Community erfragen“)
- Erzeugung in pytest oder CI
- Änderungen an der Anwendung selbst (Auswertung, Ansichten, Analyse-Log)
- Lesen des Laufwerksspeichers der CMD HD zur Fehlersuche
- Andere Emulatoren oder echte Hardware als Quelle
