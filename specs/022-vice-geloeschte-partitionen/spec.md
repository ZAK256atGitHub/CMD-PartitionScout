# Feature Specification: Gelöschte Partitionen im Testdaten-Generator

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-15

**Status**: Implemented

**Input**: User description: "Testdaten-Generator (tools/vice_testdata, Spec 021) um Szenarien mit gelöschten Partitionen erweitern. Das Werkzeug soll Partitionen nicht nur anlegen, sondern auch mit HD-Tools (Menüpunkt 5 „Delete“) löschen können, damit echte DHD-Abbilder mit gelöschten Partitionen entstehen. Bekanntes Verhalten von HD-Tools: Beim Löschen rückt HD-Tools die nachfolgenden Partitionen samt Daten nach vorne, es bleibt keine Lücke im Plattenbereich; der gelöschte Eintrag bleibt als Rest in der Partitionstabelle stehen (nur das Typ-Byte wird 00, Name, Start und Größe bleiben erhalten, der Start des Rests zeigt danach auf eine andere Partition); neue Partitionen werden hinten angehängt; Lücken in der Nummerierung entstehen. Szenarien beschreiben deshalb eine Abfolge von Schritten (anlegen, löschen, wieder anlegen) statt nur einer Liste anzulegender Partitionen. Die Sollwerte liefert weiterhin der emulierte C64 per $=P; zusätzlich sollen Reste mit Typ 00 in den Sollwerten bzw. Tests erkennbar sein. Mindestens ein neues Szenario „geloescht“ mit Löschen in der Mitte, Löschen der letzten Partition und Neuanlegen danach. Ergebnisse werden wie bisher gescrubbt unter test_data/real/ abgelegt und von den Tests über das Fixture real_image genutzt; der Parser von CMD PartitionScout soll gegen diese Abbilder geprüft werden (Reste/gelöschte Einträge, Nachrücken). Analyse-Log prüfen: Die Auswertung selbst ändert sich voraussichtlich nicht, aber neue Tests gegen die Abbilder sollen auch die Hinweise des Analyse-Logs abdecken."

Hintergrund: Spec 021 (`specs/021-vice-testdaten-generator/`), Vorversuch zum Löschen in `docs/OFFENE_PUNKTE.md` (Punkt „Reale Testdaten über VICE erzeugen“, „Partitionen löschen mit HD-Tools erprobt“) und offener Punkt „Weitere VICE-Szenarien für den Testdaten-Generator“.

## Clarifications

### Session 2026-12-15

- Q: Soll das Szenario `geloescht` beim Neuanlegen eine gerade gelöschte Nummer wiederverwenden oder eine nie belegte Nummer? → A: Beides: eine Partition wird mit einer gelöschten Nummer neu angelegt, eine weitere mit einer bisher unbenutzten Nummer; es wird so viel gelöscht, dass danach mindestens zwei Reste übrig bleiben.

## User Scenarios & Testing *(mandatory)*

Akteure: der **Entwickler**, der mit dem Testdaten-Generator Abbilder erzeugt und eincheckt, und die **Testsuite**, die die eingecheckten Abbilder verwendet (lokal und in CI, ohne VICE).

### User Story 1 - Ein Szenario mit gelöschten Partitionen erzeugen (Priority: P1)

Als Entwickler möchte ich in einer Szenariodatei eine Abfolge von Schritten beschreiben, also Partitionen anlegen, einzelne wieder löschen und danach neue anlegen. Das Werkzeug soll diese Schritte mit HD-Tools im Emulator genau so ausführen. So entsteht ein echtes Abbild, in dem HD-Tools selbst gelöscht, nachgerückt und Reste hinterlassen hat, und nicht unser eigenes Verständnis davon.

**Why this priority**: Kern des Features. Ohne ein so erzeugtes Abbild gibt es nichts zu prüfen.

**Independent Test**: Mit eingerichteten Voraussetzungen `build geloescht` aufrufen. Danach liegen das Abbild, die Sollwerte und der Manifesteintrag für „geloescht“ unter `test_data/real/`. Die Partitionsliste des C64 enthält die gelöschten Partitionen nicht mehr, wohl aber die danach angelegten.

**Acceptance Scenarios**:

1. **Given** eine Szenariodatei beschreibt Schritte „anlegen“ und „löschen“ in einer festen Reihenfolge, **When** der Entwickler `build <szenario>` aufruft, **Then** führt das Werkzeug die Schritte in genau dieser Reihenfolge mit HD-Tools aus und meldet jeden Schritt mit Ergebnis und Dauer.
2. **Given** ein Löschschritt nennt eine Partition über ihre Nummer, **When** das Werkzeug sie löscht, **Then** wählt es in HD-Tools genau diese Partition aus, prüft vor der Bestätigung Nummer und Name auf dem Bildschirm und bricht ohne Löschen ab, wenn sie nicht übereinstimmen.
3. **Given** ein Löschschritt nennt eine Nummer, die zu diesem Zeitpunkt nicht belegt ist, **When** das Szenario geladen wird, **Then** meldet das Werkzeug den Fehler in der Szenariodatei, bevor VICE startet.
4. **Given** ein Szenario ist fertig, **When** das Werkzeug die Sollwerte schreibt, **Then** stammen die belegten Partitionen weiterhin aus der Liste `$=P` des C64. Zusätzlich halten die Sollwerte fest, welche Nummern gelöscht wurden und welchen Namen diese Partitionen trugen, abgeleitet aus den Schritten des Szenarios.
5. **Given** die bisherigen Szenarien (`leer`, `alle_typen`, `volle_tabelle`, `hinter_dateiende`) beschreiben nur anzulegende Partitionen, **When** sie nach diesem Feature erneut erzeugt werden, **Then** bleiben ihre Szenariodateien gültig und ihre Abbilder byte-gleich (`UNVERÄNDERT`).

---

### User Story 2 - Die Auswertung an gelöschten Partitionen prüfen (Priority: P1)

Als Entwickler möchte ich, dass die Testsuite das neue Abbild auswertet und mit den Sollwerten vergleicht. Die Partitionsliste der Anwendung soll mit der des C64 übereinstimmen. Reste gelöschter Partitionen dürfen weder als Partition erscheinen noch falsche Hinweise auslösen, z. B. eine Überlappung, weil der Start eines Rests auf eine nachgerückte Partition zeigt.

**Why this priority**: Erst die Tests bringen den Nutzen. Gelöschte Partitionen sind im Alltag häufig, die bisherigen echten Abbilder enthalten aber keine.

**Independent Test**: `pytest` in einem frischen Klon ausführen. Die neuen Tests zum Szenario „geloescht“ laufen ohne VICE und bestehen.

**Acceptance Scenarios**:

1. **Given** das eingecheckte Abbild „geloescht“, **When** die Anwendung es auswertet, **Then** entspricht ihre Partitionsliste in Nummer, Name und Typ genau der Liste `$=P` des C64.
2. **Given** dasselbe Abbild, **When** die Anwendung es auswertet, **Then** sind die gelöschten Nummern in der Partitionstabelle als leere Einträge (Typ `00`) erkennbar. Ihr Name ist im Rohinhalt noch vorhanden.
3. **Given** dasselbe Abbild, **When** die Anwendung die Lage der belegten Partitionen auswertet, **Then** liegen sie lückenlos hintereinander (HD-Tools ist nachgerückt), und es gibt keine Überlappungen.
4. **Given** dasselbe Abbild, **When** das Analyse-Log aufgebaut wird, **Then** enthält es keine Fehler und nur die Hinweise, die das Szenario erwartet. Die Reste der gelöschten Einträge werden im Log bei den übersprungenen leeren Einträgen ihres Sektors mitgezählt.

---

### User Story 3 - Löschen zuverlässig und schnell genug (Priority: P2)

Als Entwickler möchte ich, dass das Löschen genauso robust läuft wie das Anlegen: Fehler bricht das Werkzeug mit Bildschirmfoto und Diagnose ab, und `build --all` bleibt in einem vertretbaren Zeitrahmen.

**Why this priority**: Wichtig für den Alltag mit dem Werkzeug, aber nachrangig gegenüber dem Erzeugen und Prüfen selbst.

**Independent Test**: `build --all` zweimal hintereinander aufrufen. Beim zweiten Lauf melden alle Szenarien `UNVERÄNDERT`.

**Acceptance Scenarios**:

1. **Given** HD-Tools zeigt beim Löschen einen unerwarteten Bildschirm, **When** das Werkzeug es bemerkt, **Then** bricht es das Szenario mit Bildschirmtext, Bildschirmfoto und Diagnoseordner ab, und die bisherigen Dateien des Szenarios bleiben unverändert.
2. **Given** dasselbe Szenario wird mit derselben VICE-Version erneut erzeugt, **When** der Lauf endet, **Then** ist das gescrubbte Abbild byte-gleich zur vorhandenen Fassung.

---

### Edge Cases

- Gelöscht wird die zuletzt angelegte Partition (am Ende des belegten Bereichs). Dann rückt nichts nach. Der Rest zeigt auf freien Platz.
- Gelöscht wird eine Partition in der Mitte. Die nachfolgenden Partitionen rücken nach vorne, und der Start des Rests zeigt danach in eine andere Partition.
- Nach dem Löschen wird eine neue Partition angelegt. HD-Tools schlägt dafür die erste freie Nummer vor, möglicherweise die gerade gelöschte. Das Szenario `geloescht` legt bewusst eine Partition mit einer gelöschten Nummer neu an: Ihr Eintrag in der Tabelle muss danach die neue Partition beschreiben, und diese Nummer zählt nicht mehr zu den gelöschten Nummern. Wie HD-Tools den alten Rest dabei überschreibt, halten die Sollwerte fest, ohne es vorwegzunehmen.
- Nach dem Löschen hat die Nummerierung Lücken. HD-Tools überspringt beim Blättern belegte Nummern, und das Werkzeug muss gelöschte Nummern als frei behandeln.
- Ein Szenario löscht dieselbe Nummer zweimal, ohne sie dazwischen neu anzulegen. Das ist ein Fehler der Szenariodatei.
- Ein Szenario löscht die Systempartition 0. Das ist ein Fehler der Szenariodatei, denn HD-Tools bietet sie nicht zum Löschen an.
- Der Hänger beim Lesen der Tabelle (behoben durch den Patch von HD-Tools) betrifft auch das Löschen, weil HD-Tools dort ebenfalls die Tabelle liest. Die Absicherung mit Neustart muss dann am richtigen Schritt weitermachen, ohne einen Schritt doppelt oder gar nicht auszuführen.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Eine Szenariodatei MUSS eine geordnete Folge von Schritten beschreiben können. Jeder Schritt ist „Partition anlegen“ (mit Nummer, Name, Typ und ggf. Größe wie bisher) oder „Partition löschen“ (mit Nummer).
- **FR-002**: Bisherige Szenariodateien, die nur anzulegende Partitionen auflisten, MÜSSEN gültig bleiben und dieselbe Wirkung haben wie bisher.
- **FR-003**: Beim Laden MUSS das Werkzeug die Schritte prüfen. Gemeldet wird ein Löschen einer zu diesem Zeitpunkt nicht belegten Nummer, ein Löschen der Partition 0, ein Anlegen einer belegten Nummer und Werte außerhalb der zulässigen Bereiche. Die Meldung nennt Datei, Schritt und Grund und kommt, bevor VICE startet.
- **FR-004**: Das Werkzeug MUSS Partitionen mit HD-Tools über den Menüpunkt „Delete“ löschen. Es wählt die Partition über ihre Nummer aus und prüft vor der Bestätigung Nummer und Name auf dem Bildschirm. Stimmen sie nicht, antwortet es mit „N“ und bricht ab.
- **FR-005**: Das Werkzeug MUSS die Schritte in der Reihenfolge der Szenariodatei ausführen. Jeder Schritt wird mit Art, Nummer, Name, Dauer und Fortschritt gemeldet.
- **FR-006**: Bricht ein Schritt wegen des bekannten Hängers ab, MUSS das Werkzeug wie beim Anlegen mit frischem VICE beim selben Schritt weitermachen. Kein Schritt darf doppelt oder gar nicht ausgeführt werden.
- **FR-007**: Die Sollwerte MÜSSEN wie bisher die Partitionsliste `$=P` des C64 enthalten. Bei Szenarien, die Schritte beschreiben, MÜSSEN sie zusätzlich die Schritte des Szenarios und die daraus folgenden gelöschten Nummern mit ihrem Namen enthalten.
- **FR-008**: Das Werkzeug MUSS nach dem letzten Schritt prüfen, dass die Liste `$=P` genau die Partitionen enthält, die nach den Schritten belegt sein sollen. Abweichungen sind ein Fehler, und das Abbild wird nicht abgelegt.
- **FR-009**: Mindestens ein neues Szenario `geloescht` MUSS mitgeliefert werden. Es MUSS eine Partition in der Mitte löschen, die zuletzt angelegte Partition löschen und danach zwei Partitionen neu anlegen: eine mit einer zuvor gelöschten Nummer und eine mit einer bis dahin nie belegten Nummer. Es MUSS so viele Partitionen löschen, dass nach dem Neuanlegen mindestens zwei Reste übrig bleiben. Es MUSS mindestens zwei verschiedene Partitionstypen enthalten.
- **FR-010**: Das Abbild des neuen Szenarios MUSS wie bisher gescrubbt, komprimiert und mit Sollwerten und Manifesteintrag unter `test_data/real/` abgelegt werden. Ein erneutes Erzeugen mit derselben VICE-Version MUSS ein byte-gleiches Abbild liefern.
- **FR-011**: Die Testsuite MUSS das neue Abbild auswerten. Sie prüft, dass die Partitionsliste der Anwendung der Liste `$=P` entspricht, dass die gelöschten Nummern als leere Einträge mit erhaltenem Namen vorliegen, dass die mit einer gelöschten Nummer neu angelegte Partition als belegte Partition mit ihrem neuen Namen erscheint und dass die belegten Partitionen ohne Lücke und ohne Überlappung liegen.
- **FR-012**: Die Testsuite MUSS für das neue Abbild prüfen, dass das Analyse-Log keine Fehler enthält, nur die erwarteten Hinweise zeigt und die gelöschten Einträge bei den übersprungenen leeren Einträgen ihres Sektors mitzählt.
- **FR-013**: Die bisherigen Szenarien MÜSSEN nach dem Feature unverändert erzeugt werden (`UNVERÄNDERT`), und alle bisherigen Tests MÜSSEN weiter bestehen.
- **FR-014**: Die README des Werkzeugs MUSS das Schrittformat der Szenariodateien und das neue Szenario beschreiben.

### Key Entities

- **Szenario**: Name, Beschreibung, Plattengröße, erwartete Hinweise und neu eine geordnete Folge von **Schritten**. Die bisherige reine Liste anzulegender Partitionen ist der Sonderfall „nur Anlegeschritte“.
- **Schritt**: Art („anlegen“ oder „löschen“) und Nummer. Beim Anlegen kommen Name, Typ und ggf. Größe dazu.
- **Gelöschter Eintrag (Rest)**: Eintrag der Partitionstabelle mit Typ `00`, dessen Name (und Start und Größe) aus der Zeit vor dem Löschen stammt. Die Anwendung behandelt ihn als leer.
- **Sollwerte**: Liste `$=P` des C64, Laufwerksstatus, Werte und Schritte aus dem Szenario sowie die gelöschten Nummern mit Namen.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Das Szenario `geloescht` lässt sich mit einem einzigen Befehl ohne weitere Eingaben erzeugen, in höchstens 2 Minuten.
- **SC-002**: `build --all` mit allen Szenarien einschließlich `geloescht` dauert höchstens 12 Minuten.
- **SC-003**: Zwei aufeinanderfolgende Läufe von `build --all` liefern beim zweiten Lauf für alle Szenarien `UNVERÄNDERT`.
- **SC-004**: Die neuen Tests zum Szenario `geloescht` laufen ohne VICE und bestehen. Die gesamte Testsuite besteht weiter ohne zusätzliche Skips.
- **SC-005**: Das Abbild `geloescht` enthält nach dem Neuanlegen mindestens zwei gelöschte Einträge (Reste), davon mindestens einen, dessen alter Start nach dem Nachrücken in einer anderen belegten Partition liegt.

## Assumptions

- Die Liste `$=P` des C64 zeigt nur belegte Partitionen, keine Reste mit Typ `00`. Die Sollwerte für die Reste werden deshalb aus den Schritten des Szenarios abgeleitet (Nummer und Name), nicht vom C64 gelesen. Start und Größe der Reste werden nicht als absolute Sollwerte festgelegt, weil sie vom Verhalten von HD-Tools abhängen.
- Das Verhalten von HD-Tools beim Löschen entspricht dem Vorversuch: Nachrücken der folgenden Partitionen, Rest mit Typ `00` und erhaltenem Namen, neue Partitionen hinten. Weicht es ab, halten die Sollwerte das tatsächliche Ergebnis fest. Die Erwartungen in den Tests werden dann angepasst.
- Die Auswertung der Anwendung behandelt Einträge mit Typ `00` schon heute als leer und führt sie im Analyse-Log als leere Einträge. Das Feature ändert die Auswertung voraussichtlich nicht. Zeigt sich beim Prüfen ein Fehler der Auswertung, wird er als eigener Bugfix behandelt und mit dem Analyse-Log mitgezogen (CLAUDE.md, Spec 017).
- Reste in der Anwendung sichtbar zu machen, etwa als „gelöscht“ in der Tabelle, gehört nicht zu diesem Feature.
- Weitere Szenarien aus dem offenen Punkt (verschiedene Plattengrößen, Startversatz X ≠ 0, mehrere LUNs/IDs) gehören nicht zu diesem Feature.
- Der Patch von HD-Tools (`$5043` = `$6F`) ist aktiv. Die Absicherung mit Neustart bleibt für seltene Fälle wie Aussetzer der VM bestehen.
- VICE 3.9, ROMs und die HD-System-Disk sind wie für Spec 021 eingerichtet.
