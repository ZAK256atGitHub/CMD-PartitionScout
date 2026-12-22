# Feature Specification: Windows-Release als portables ZIP für x64 und ARM64

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-22

**Status**: Implemented (22.12.2026) – Probebau auf GitHub grün, Handtest auf Windows 11 x64 bestanden; ARM64 von Hand und das nächste Release offen

**Input**: User description: "Windows-Release als portables ZIP für x64 und ARM64 (Erweiterung von Spec 038 „release-linux“ und Spec 039 „release-linux-targz-arm64“; Teil des offenen Punkts „GitHub-Actions-Workflow für die Erstellung von Releases für Windows, macOS und Linux“ in docs/OFFENE_PUNKTE.md). Neu: je ein portables ZIP der eigenständig lauffähigen Anwendung für Windows x64 und Windows ARM64, als weitere Dateien desselben GitHub-Releases und in der gemeinsamen SHA256SUMS. Kein Installer, keine Code-Signatur; README und Release-Notizen erklären die SmartScreen-Warnung und die Prüfsummen. Die Tests werden Windows-tauglich und laufen auf GitHub unter Windows als Bedingung für das Windows-Paket, einschließlich der Dateisperre. App-Symbol in der .exe, kein Konsolenfenster, Selbsttest, Bestandsliste und Lizenzhinweise auch für Windows, Probebau ohne Release wie bisher, Linux-Pakete unverändert. Nicht im Umfang: macOS, Installer, Signatur. Prüfen, ob das Analyse-Log betroffen ist."

## Clarifications

### Session 2026-12-22

- Q: In welcher Form erscheint das Windows-Paket? → A: Nur als portables ZIP (entpacken und starten), kein Installer und kein Startmenü-Eintrag.
- Q: Für welche Architekturen? → A: x64 und ARM64.
- Q: Wie geht das Release mit der SmartScreen-Warnung um? → A: Unsigniert; README und Text des Releases erklären die Warnung und die Prüfsummen.
- Q: Laufen die Tests auch unter Windows? → A: Ja, vor dem Release; sie werden dafür Windows-tauglich gemacht und sind Bedingung für das Windows-Paket.
- Q: Was geschieht unter Windows, wenn ein anderes Programm (z. B. VICE) das Abbild zum Schreiben geöffnet hat? → A: Die Anwendung meldet „bereits gesperrt“ und öffnet es nicht; so kann sich das Abbild während der Ansicht nicht ändern. Unter Linux bleibt das Verhalten wie bisher.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Windows-Anwender startet die Anwendung ohne Installation (Priority: P1)

Als Windows-Anwender (x64 oder ARM64) möchte ich ein ZIP von der Release-Seite herunterladen, entpacken und CMD PartitionScout per Doppelklick starten, ohne Python oder etwas anderes zu installieren.

**Why this priority**: Das ist der eigentliche Nutzen; bisher müssen Windows-Anwender aus dem Quelltext starten.

**Independent Test**: Das ZIP eines Probebaus auf einem Windows-Rechner ohne Python entpacken, das Programm starten und ein Testabbild öffnen.

**Acceptance Scenarios**:

1. **Given** ein unterstütztes Windows ohne Python, **When** der Anwender das ZIP seiner Architektur entpackt, **Then** entsteht genau ein Ordner `CMD-PartitionScout-<Version>-windows-<Architektur>\` mit dem Programm `cmd-partitionscout.exe`, seinen Bibliotheken, den Lizenzhinweisen und einer kurzen Anleitung (deutsch und englisch).
2. **Given** der entpackte Ordner, auch in einem Pfad mit Leerzeichen und Umlauten, **When** der Anwender das Programm per Doppelklick startet, **Then** öffnet sich das Hauptfenster ohne Konsolenfenster und ohne Administratorrechte.
3. **Given** das Programm im Explorer und in der Taskleiste, **When** der Anwender es ansieht, **Then** zeigt es das App-Symbol.
4. **Given** die laufende Anwendung, **When** der Anwender ein DHD-Abbild öffnet und „Über“ aufruft, **Then** zeigt sie dieselben Ansichten und dasselbe Analyse-Log wie unter Linux, die richtige Version und im Reiter „Lizenzen“ alle mitgelieferten Bestandteile.

---

### User Story 2 - Anwender versteht die Windows-Warnung und kann den Download prüfen (Priority: P2)

Als Windows-Anwender möchte ich vor dem ersten Start wissen, warum Windows vor einem unbekannten Herausgeber warnt, wie ich die Echtheit der Datei prüfe und wie ich das Programm trotzdem starte.

**Why this priority**: Ohne Signatur kann beim ersten Start eine Warnung erscheinen; ohne Erklärung brechen Anwender dort ab.

**Independent Test**: Mit README und Text des Releases den Download prüfen und das Programm trotz Warnung starten.

**Acceptance Scenarios**:

1. **Given** README (beide Sprachen) und Text des Releases, **When** der Anwender sie liest, **Then** erfährt er, dass die Pakete nicht signiert sind, wie die Warnung aussieht und wie er danach startet.
2. **Given** ZIP und `SHA256SUMS`, **When** der Anwender den genannten Windows-Befehl ausführt, **Then** kann er die Prüfsumme ohne Zusatzprogramm vergleichen.
3. **Given** mehrere Dateien im Release, **When** der Anwender sie liest, **Then** erkennt er am Dateinamen und in der Tabelle, welche für sein System gedacht ist.

---

### User Story 3 - Entwickler prüft den Stand auch unter Windows (Priority: P1)

Als Entwickler ohne eigenen Windows-Rechner möchte ich, dass die Tests auf GitHub auch unter Windows laufen, damit Windows-Fehler auffallen, bevor Anwender sie finden.

**Why this priority**: Die Anwendung wurde nur unter Linux getestet; insbesondere die Sperre geöffneter Dateien ist unter Windows nie wirklich gelaufen.

**Independent Test**: Den Prüflauf auf GitHub starten: Die Tests laufen unter Windows vollständig durch.

**Acceptance Scenarios**:

1. **Given** ein gesendeter Stand, **When** der Prüflauf startet, **Then** laufen die Tests unter Linux und unter Windows.
2. **Given** ein Test, der nur auf einem System sinnvoll ist, **When** er auf dem anderen läuft, **Then** wird er mit Begründung übersprungen und nicht als Fehler gewertet.
3. **Given** ein echtes Windows, **When** ein Abbild geöffnet ist, **Then** weisen Tests nach, dass ein zweites Öffnen als gesperrt erkannt wird, das Abbild trotz Sperre vollständig gelesen wird und nach dem Schließen wieder frei ist.
4. **Given** die Tests scheitern unter Windows, **When** ein Release-Lauf läuft, **Then** ist er rot und es entsteht kein Release.

---

### User Story 4 - Entwickler veröffentlicht alle Pakete mit demselben Befehl (Priority: P2)

Als Entwickler möchte ich weiterhin mit dem einen Release-Befehl alle Pakete für Linux und Windows gemeinsam veröffentlichen, oder gar keines.

**Why this priority**: Der Ablauf besteht; er wird breiter.

**Independent Test**: Ein Probebau legt sechs Pakete als Ergebnis ab und kein Release an.

**Acceptance Scenarios**:

1. **Given** ein neuer Versions-Tag, **When** alle Prüfungen grün sind, **Then** enthält das Release die vier Linux-Pakete, die zwei Windows-ZIPs und eine `SHA256SUMS` über alle sechs.
2. **Given** ein Bau, eine Bestandsprüfung oder ein Starttest scheitert, **When** der Lauf endet, **Then** ist er rot und es entsteht kein Release.
3. **Given** ein Start ohne Tag, **When** der Lauf endet, **Then** liegen alle Pakete als Probe-Pakete am Lauf, ohne Release.

---

### Edge Cases

- Falsche Architektur: Das ARM64-Paket startet nicht auf x64; die README nennt, wo Windows den Systemtyp anzeigt.
- Start direkt aus dem ZIP, ohne zu entpacken: funktioniert nicht; Anleitung und README sagen, dass zuerst entpackt werden muss.
- Zu altes Windows: README und Text des Releases nennen die Mindestversion.
- Ein Virenscanner meldet das unsignierte Programm: Die README verweist auf Prüfsumme und Quelltext; sie rät nicht dazu, den Schutz abzuschalten.
- Tiefer Zielordner: Lange Pfade können beim Entpacken scheitern; die Namen im ZIP bleiben deshalb so kurz, dass ein üblicher Download-Ordner genügt.
- Ein anderes Programm hat das Abbild zum Schreiben geöffnet: Unter Windows meldet die Anwendung „bereits gesperrt“; die README erklärt, dass man es dort zuerst schließt. Unter Linux lässt es sich weiterhin öffnen.
- Eine mitgelieferte Bibliothek steht nicht in der Bestandsliste: Der Lauf endet rot und nennt sie.
- Ein Programmabsturz beim Start ohne Konsolenfenster: Der Selbsttest muss im Lauf trotzdem einen Fehlercode liefern und darf nicht mit einem Dialog hängen bleiben (Zeitgrenze).
- Ein Windows-Runner ist nicht verfügbar: kein Release; der Lauf lässt sich für denselben Tag neu starten (Spec 038).

## Requirements *(mandatory)*

### Functional Requirements

**Pakete**

- **FR-001**: Der Release-Workflow MUST für Windows x64 und ARM64 je ein ZIP bauen, benannt `CMD-PartitionScout-<Version>-windows-x64.zip` bzw. `…-windows-arm64.zip`; Probe-Pakete tragen wie bisher `-probe` hinter der Version.
- **FR-002**: Das ZIP MUST genau einen obersten Ordner mit dem Namen des ZIP ohne Endung enthalten, darin die eigenständig lauffähige Anwendung, die Lizenzhinweise und eine kurze Anleitung (deutsch und englisch).
- **FR-003**: Jedes Paket MUST ein natives Programm seiner Architektur enthalten; der Bau MUST das am Programm selbst prüfen, weil Windows auf ARM auch x64-Programme startet.
- **FR-004**: Das Programm MUST ohne Konsolenfenster, ohne Administratorrechte und ohne Installation starten.
- **FR-005**: Das App-Symbol MUST in das Programm eingebettet sein, mindestens in den Größen 16, 24, 32, 48 und 256, erzeugt aus den vorhandenen Symboldateien.
- **FR-006**: Die Qt-Bibliotheken MUST als einzelne, austauschbare Dateien im Ordner liegen (LGPL).
- **FR-007**: Version und Lizenzhinweise im „Über“-Fenster MUST wie bei den Linux-Paketen erscheinen; es MUST nur Bestandteile nennen, die im jeweiligen Paket stecken.

**Prüfen und veröffentlichen**

- **FR-008**: Die Tests MUST unter Windows laufen. Tests, die nur für ein System gelten, MUST mit Begründung übersprungen werden; Tests der allgemeinen Funktion MUST NOT allein wegen Windows entfallen.
- **FR-009**: Die Dateisperre MUST auf echtem Windows ohne Nachbildung getestet werden (US3 Szenario 3). Zeigt sich dabei ein Fehler, MUST er in diesem Feature behoben werden.
- **FR-010**: Der Prüflauf nach jedem Senden MUST die Tests unter Linux und Windows x64 ausführen; der Release-Workflow MUST sie vor dem Bau ebenso verlangen.
- **FR-011**: Der Workflow MUST für jedes Windows-Paket die Bestandsprüfung ausführen und bei einer Bibliothek ohne Eintrag rot enden.
- **FR-012**: Der Workflow MUST das Programm aus jedem fertigen, wieder entpackten ZIP auf einem System seiner Architektur einmal mit dem Selbsttest starten; Fehler oder Zeitüberschreitung MUST ihn rot enden lassen.
- **FR-013**: Das Release MUST erst entstehen, wenn alle Bauten und Prüfungen für Linux und Windows grün sind, und genau eine `SHA256SUMS` über alle sechs Pakete enthalten. Die übrigen Regeln aus Spec 038 und 039 gelten unverändert.
- **FR-014**: Die Linux-Pakete MUST ihre Namen, ihren Bauweg und dieselben Dateien und Bestandteile behalten; der Inhalt einzelner Dateien (Programmcode, Bestandsliste) darf sich durch dieses Feature ändern.
- **FR-015**: Der Text des Releases MUST deutsch und englisch die Windows-Pakete, ihren Start, die Mindestversion, die fehlende Signatur mit der Warnung und das Prüfen der Prüfsumme unter Windows beschreiben.

**Tests und Dokumentation**

- **FR-016**: Automatische Tests MUST die Windows-Einträge des Workflows, die Dateinamen, den Aufbau des ZIP, das Symbol und den Text des Releases absichern.
- **FR-017**: `README.md` und `README.de.md` MUST gemeinsam ergänzt werden (US2), ebenso `docs/VEROEFFENTLICHEN.md` und `docs/OFFENE_PUNKTE.md` (Windows erledigt, macOS offen).
- **FR-018**: Der neue Stand MUST `python -m tools.check` und `python -m tools.publish check` ohne Funde bestehen.

### Key Entities

- **Paket**: Programmdatei des Releases, bestimmt durch System, Architektur und Format; künftig sechs je Release.
- **Programmordner**: oberster Ordner des ZIP mit Programm, Bibliotheken, Lizenzhinweisen und Anleitung.
- **Bestandsliste**: ordnet jede mitgelieferte Bibliothek ihrem Lizenzhinweis zu, künftig auch für Windows.
- **Prüfsummendatei**: eine `SHA256SUMS` über alle Pakete.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Das nächste Release enthält sechs Pakete und eine Prüfsummendatei, deren Werte für alle sechs stimmen.
- **SC-002**: Vom Download bis zum offenen Hauptfenster braucht ein Windows-Anwender höchstens drei Schritte, dazu gegebenenfalls das Bestätigen der Warnung.
- **SC-003**: Jedes Windows-Paket besteht den Selbsttest auf seiner Architektur; das x64-Paket öffnet zusätzlich in einem Handtest unter Windows ein Testabbild.
- **SC-004**: Für 100 % der mitgelieferten Bestandteile beider Windows-Pakete steht ein Eintrag mit Lizenztext im Reiter „Lizenzen“.
- **SC-005**: Unter Windows scheitert kein Test, und jeder übersprungene Test nennt einen systembedingten Grund.
- **SC-006**: Jedes Windows-Paket ist höchstens 200 MB groß.
- **SC-007**: Ein vollständiger Release-Lauf dauert höchstens 60 Minuten.

## Assumptions

- GitHub stellt für öffentliche Repos Windows-Runner für x64 und ARM64 kostenlos bereit; Python 3.14 und das Packwerkzeug gibt es für beide. Der Plan prüft das.
- Die Mindestversion von Windows folgt aus der verwendeten Qt-Version; der Plan ermittelt sie.
- Der Prüflauf nach jedem Senden nutzt nur Windows x64; ARM64 wird beim Release-Bau durch Bestandsprüfung und Selbsttest abgedeckt.
- Für den Handtest findet sich ein Windows-Rechner oder eine virtuelle Maschine. Ein Handtest auf ARM64 ist wünschenswert, aber keine Bedingung.
- `v0.1.0` wird nicht nachträglich ergänzt; die Windows-Pakete erscheinen ab dem nächsten Release. Der Release-Befehl ändert sich nicht.
- Analyse-Log voraussichtlich nicht betroffen, weil sich die Auswertung nicht ändert. Muss wegen FR-009 das Sperren oder Öffnen von Dateien geändert werden, ist das Log (Schritte zum Öffnen) zu prüfen und bei Bedarf mitzuziehen.

## Out of Scope

- macOS
- Installer, Startmenü-Eintrag, Verknüpfen von Dateiendungen, automatische Updates
- Code-Signatur, Microsoft Store, winget und ähnliche Paketquellen
- 32-Bit-Windows
- Tests mit weiteren Python-Versionen
- Der Testdaten-Generator unter Windows, soweit er VICE startet
