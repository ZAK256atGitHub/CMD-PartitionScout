# Feature Specification: macOS-Release als DMG für Intel und Apple Silicon

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-23

**Status**: In Umsetzung (lokal fertig am 23.12.2026; Prüflauf und Probebau auf GitHub grün; Durchsicht der Fotos offen)

**Input**: User description: "macOS-Release als DMG für Intel (x64) und Apple Silicon (arm64), Erweiterung von Spec 038, 039 und 040. Neu: je ein DMG mit CMD PartitionScout.app, Verknüpfung auf „Programme“ und README.txt (deutsch/englisch), als weitere Dateien desselben GitHub-Releases und in der gemeinsamen SHA256SUMS (acht Pakete oder keines). Mindestversion macOS 14. Kein Apple-Konto: nur Ad-hoc-Signatur, keine Notarisierung; README und Release-Text erklären „Dennoch öffnen“ und die Prüfsumme und weisen darauf hin, dass die Pakete noch nicht von Hand auf einem Mac getestet sind. Eigenes Mac-Symbol auf dunkler, abgerundeter Kachel. Ganze Testsuite unter macOS auf Apple Silicon und Intel. Mehrere Bildschirmfotos verschiedener Testszenarien als Artefakt des Laufs. Bestandsliste, Lizenzhinweise und Selbsttest auch für macOS; Linux- und Windows-Pakete unverändert. Nicht im Umfang: Notarisierung, Universal-Paket, Homebrew, Verknüpfung von .dhd, Tastenkürzel. Prüfen, ob das Analyse-Log betroffen ist."

## Clarifications

### Session 2026-12-23

- Q: Ein Paket je Architektur oder ein gemeinsames? → A: Zwei Pakete, je eines für Intel und Apple Silicon.
- Q: In welchem Format? → A: Nur DMG.
- Q: Signieren und von Apple beglaubigen lassen? → A: Nein, kein Apple-Konto; README und Text des Releases erklären die Freigabe beim ersten Start.
- Q: Wie sieht das Mac-Symbol aus? → A: Eigene Fassung, heutiges Motiv auf dunkler, abgerundeter Kachel; der Entwickler sieht den Entwurf vor der Übernahme.
- Q: Auf welchen Macs laufen die Tests? → A: Die ganzen Tests auf Apple Silicon und Intel, nach jedem Senden und vor dem Release.
- Q: Es gibt keinen Mac für einen Handtest. Was erfahren Anwender? → A: Ein kurzer Hinweis: automatisch geprüft, noch nicht von Hand getestet, Rückmeldungen bitte als Issue.
- Q: Bildschirmfotos aus dem Lauf? → A: Ja, mehrere Fotos mit verschiedenen Testszenarien.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Mac-Anwender startet die Anwendung ohne Python (Priority: P1)

Als Mac-Anwender (Intel oder Apple Silicon) möchte ich ein DMG herunterladen, die App nach „Programme“ ziehen und starten, ohne Python oder etwas anderes zu installieren.

**Why this priority**: Das ist der eigentliche Nutzen; bisher müssen Mac-Anwender aus dem Quelltext starten.

**Independent Test**: Das DMG eines Probebaus auf einem Mac einhängen, die App herauskopieren, starten und ein Testabbild öffnen.

**Acceptance Scenarios**:

1. **Given** ein Mac mit macOS 14.4 oder neuer, **When** der Anwender das DMG seiner Architektur öffnet, **Then** sieht er die App „CMD PartitionScout“, eine Verknüpfung auf „Programme“ und eine kurze Anleitung (deutsch und englisch).
2. **Given** die kopierte und freigegebene App, auch in einem Ordner mit Leerzeichen und Umlauten, **When** der Anwender sie startet, **Then** öffnet sich das Hauptfenster ohne Terminalfenster und ohne Administratorrechte.
3. **Given** die App im Finder und im Dock, **When** der Anwender sie ansieht, **Then** zeigt sie das Mac-Symbol auf dunkler Kachel.
4. **Given** die laufende App, **When** der Anwender ein DHD-Abbild öffnet und „Über“ aufruft, **Then** zeigt sie dieselben Ansichten und dasselbe Analyse-Log wie unter Linux, die richtige Version und im Reiter „Lizenzen“ alle mitgelieferten Bestandteile.
5. **Given** die laufende App, **When** der Anwender das Anwendungsmenü öffnet, **Then** findet er dort „Über CMD PartitionScout“, „Über Qt“ und genau einen Eintrag zum Beenden.

---

### User Story 2 - Anwender versteht die Sperre beim ersten Start (Priority: P2)

Als Mac-Anwender möchte ich wissen, warum macOS die App zuerst blockiert, wie ich den Download prüfe und wie ich die App freigebe.

**Why this priority**: Ohne Beglaubigung durch Apple blockiert macOS den ersten Start; ohne Erklärung endet der Versuch dort.

**Independent Test**: README und Text des Releases mit Apples Anleitung vergleichen und die Schritte daran nachvollziehen.

**Acceptance Scenarios**:

1. **Given** README (beide Sprachen), Text des Releases und Anleitung im DMG, **When** der Anwender sie liest, **Then** erfährt er, dass die App nicht von Apple beglaubigt ist und wie er sie unter „Systemeinstellungen“ → „Datenschutz & Sicherheit“ mit „Dennoch öffnen“ freigibt.
2. **Given** DMG und `SHA256SUMS`, **When** der Anwender den genannten Befehl ausführt, **Then** kann er die Prüfsumme ohne Zusatzprogramm vergleichen.
3. **Given** zwei DMG-Dateien, **When** der Anwender die README liest, **Then** erfährt er, wo macOS den Prozessor nennt und welche Datei passt.
4. **Given** README und Text des Releases, **When** der Anwender sie liest, **Then** sieht er den Hinweis, dass die Mac-Pakete noch nicht von Hand getestet sind, und wo er Rückmeldung geben kann.

---

### User Story 3 - Entwickler prüft den Stand ohne eigenen Mac (Priority: P1)

Als Entwickler ohne Mac möchte ich, dass die Tests auf GitHub auf beiden Mac-Architekturen laufen, und Bildschirmfotos der Anwendung ansehen, damit Fehler vor den Anwendern auffallen.

**Why this priority**: Es gibt keinen Handtest; die automatischen Prüfungen und die Fotos sind die einzige Kontrolle.

**Independent Test**: Prüflauf und Probebau auf GitHub starten: Die Tests laufen auf beiden Architekturen durch, die Fotos liegen am Lauf.

**Acceptance Scenarios**:

1. **Given** ein gesendeter Stand, **When** der Prüflauf startet, **Then** laufen die Tests unter Linux, Windows, macOS auf Apple Silicon und macOS auf Intel.
2. **Given** ein Test, der nur auf einem anderen System sinnvoll ist, **When** er unter macOS läuft, **Then** wird er mit Begründung übersprungen.
3. **Given** ein echtes macOS, **When** ein Abbild geöffnet ist, **Then** weisen Tests nach, dass ein zweites Öffnen als gesperrt erkannt wird und das Abbild nach dem Schließen wieder frei ist.
4. **Given** ein Lauf des Release-Workflows, **When** er endet, **Then** liegen je Mac-Architektur mehrere Bildschirmfotos verschiedener Testszenarien am Lauf, am Dateinamen erkennbar.

---

### User Story 4 - Entwickler veröffentlicht alle Pakete mit demselben Befehl (Priority: P2)

Als Entwickler möchte ich mit dem einen Release-Befehl alle Pakete für Linux, Windows und macOS gemeinsam veröffentlichen, oder gar keines.

**Why this priority**: Der Ablauf besteht; er wird breiter.

**Independent Test**: Ein Probebau legt acht Pakete ab und kein Release an.

**Acceptance Scenarios**:

1. **Given** ein neuer Versions-Tag, **When** alle Prüfungen grün sind, **Then** enthält das Release acht Pakete und eine `SHA256SUMS` über alle acht, aber keine Bildschirmfotos.
2. **Given** Tests, Bau, Bestandsprüfung oder Starttest scheitern auf einem System, **When** der Lauf endet, **Then** ist er rot und es entsteht kein Release.
3. **Given** ein Start ohne Tag, **When** der Lauf endet, **Then** liegen alle Pakete als Probe-Pakete am Lauf, ohne Release.

---

### Edge Cases

- Falsche Architektur: Das arm64-Paket startet nicht auf einem Intel-Mac. Das x64-Paket kann auf Apple Silicon über Rosetta laufen; README empfiehlt trotzdem das passende.
- Zu altes macOS: Die App nennt dem System ihre Mindestversion, README und Text des Releases ebenso.
- Start direkt aus dem DMG: funktioniert, die Anleitung empfiehlt das Kopieren nach „Programme“.
- „Dennoch öffnen“ fehlt: Der Eintrag erscheint erst nach einem blockierten Startversuch und nur für begrenzte Zeit; die Anleitung nennt das.
- Die Anleitung rät nicht dazu, die Schutzfunktionen von macOS abzuschalten.
- Ein anderes Programm hat das Abbild geöffnet, ohne es zu sperren: wie unter Linux nicht erkennbar; es lässt sich öffnen.
- Eine mitgelieferte Bibliothek steht nicht in der Bestandsliste: Der Lauf endet rot und nennt sie.
- Ein Foto mit Fensterrahmen und Menüleiste gelingt auf dem Runner nicht: Der Lauf wird deshalb nicht rot; die Fotos der Fensterinhalte sind Pflicht.
- Ein Mac-Runner ist nicht verfügbar: kein Release; der Lauf lässt sich für denselben Tag neu starten.

## Requirements *(mandatory)*

### Functional Requirements

**Pakete**

- **FR-001**: Der Release-Workflow MUST für Intel und Apple Silicon je ein DMG bauen, benannt `CMD-PartitionScout-<Version>-macos-x64.dmg` bzw. `…-macos-arm64.dmg`; Probe-Pakete tragen `-probe` hinter der Version.
- **FR-002**: Das DMG MUST die App `CMD PartitionScout.app`, eine Verknüpfung auf „Programme“ und eine kurze Anleitung (deutsch und englisch) enthalten.
- **FR-003**: Jedes Paket MUST ein natives Programm seiner Architektur enthalten; der Bau MUST das am Programm prüfen. Fremde Architekturanteile der Bibliotheken MUST NOT mitgeliefert werden.
- **FR-004**: Die App MUST Name, Version, Mindestversion macOS 14.4 und Deutsch als Sprache angeben und ohne Terminalfenster und Administratorrechte starten.
- **FR-005**: Die App MUST ein eigenes Mac-Symbol tragen: das heutige Motiv auf dunkler, abgerundeter Kachel, in allen für macOS üblichen Größen von 16 bis 1024 Pixel. Der Entwickler MUST den Entwurf vor der Übernahme bestätigen.
- **FR-006**: Die App MUST eine gültige Ad-hoc-Signatur tragen; der Workflow MUST sie prüfen.
- **FR-007**: Die Qt-Bibliotheken MUST als einzelne, austauschbare Dateien in der App liegen (LGPL); die Anleitung MUST nennen, wie die App nach einem Austausch neu signiert wird.
- **FR-008**: Version und Lizenzhinweise im „Über“-Fenster MUST wie bei den anderen Paketen erscheinen und nur Bestandteile des jeweiligen Pakets nennen.
- **FR-009**: „Über CMD PartitionScout“, „Über Qt“ und das Beenden MUST unter macOS im Anwendungsmenü stehen, das Beenden genau einmal.

**Prüfen und veröffentlichen**

- **FR-010**: Die ganzen Tests MUST unter macOS auf Apple Silicon und Intel laufen, nach jedem Senden und im Release-Workflow vor dem Bau. Nur Tests, die für ein anderes System gelten, MUST mit Begründung übersprungen werden.
- **FR-011**: Die Dateisperre MUST auf echtem macOS ohne Nachbildung getestet werden. Zeigt sich ein Fehler, MUST er in diesem Feature behoben werden.
- **FR-012**: Der Workflow MUST jedes fertige DMG einhängen, die App herauskopieren und daran Bestandsprüfung und Selbsttest auf einem System ihrer Architektur ausführen; Fehler oder Zeitüberschreitung MUST ihn rot enden lassen.
- **FR-013**: Der Workflow MUST je Mac-Architektur Bildschirmfotos der Anwendung ablegen, mindestens: ohne Datei, Abbild mit allen Partitionstypen (hell und dunkel), gelöschte Partitionen, mehrere LUN-Dateien, großes Abbild, fehlendes Laufwerk, Konfigurationsblock, Analyse-Log und „Über“-Fenster. Sie MUST NOT Teil des Releases sein.
- **FR-014**: Das Release MUST erst entstehen, wenn alle Tests, Bauten und Prüfungen für alle Systeme grün sind, und genau eine `SHA256SUMS` über alle acht Pakete enthalten.
- **FR-015**: Die Linux- und Windows-Pakete MUST ihre Namen, ihren Bauweg und dieselben Dateien und Bestandteile behalten; der Inhalt einzelner Dateien darf sich ändern.
- **FR-016**: Der Text des Releases MUST deutsch und englisch die Mac-Pakete, die Wahl der Datei, die Mindestversion, die Freigabe beim ersten Start, das Prüfen der Prüfsumme und den fehlenden Handtest beschreiben.

**Tests und Dokumentation**

- **FR-017**: Automatische Tests MUST die Mac-Einträge der Workflows, die Dateinamen, den Inhalt des DMG, das Symbol, die Szenarien der Fotos und den Text des Releases absichern.
- **FR-018**: `README.md` und `README.de.md` MUST gemeinsam ergänzt werden (US2), ebenso `docs/VEROEFFENTLICHEN.md` und `docs/OFFENE_PUNKTE.md` (macOS und CI erledigt; neu: Handtest auf dem Mac, Beglaubigung durch Apple als spätere Möglichkeit).
- **FR-019**: Der neue Stand MUST `python -m tools.check` und `python -m tools.publish check` ohne Funde bestehen.

### Key Entities

- **Paket**: Datei des Releases, bestimmt durch System, Architektur und Format; künftig acht je Release.
- **App**: das Programm mit Bibliotheken, Lizenzhinweisen, Symbol und Angaben für macOS.
- **Bestandsliste**: ordnet jede mitgelieferte Bibliothek ihrem Lizenzhinweis zu, künftig auch für macOS.
- **Fotosatz**: Bildschirmfotos der festgelegten Szenarien einer Mac-Architektur, abgelegt am Lauf.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Das nächste Release enthält acht Pakete und eine Prüfsummendatei, deren Werte für alle acht stimmen.
- **SC-002**: Vom Download bis zum offenen Hauptfenster braucht ein Mac-Anwender höchstens drei Schritte, dazu die einmalige Freigabe.
- **SC-003**: Jedes Mac-Paket besteht den Selbsttest auf seiner Architektur.
- **SC-004**: Für 100 % der mitgelieferten Bestandteile beider Mac-Pakete steht ein Eintrag mit Lizenztext im Reiter „Lizenzen“.
- **SC-005**: Unter macOS scheitert kein Test, und jeder übersprungene Test nennt einen systembedingten Grund.
- **SC-006**: Jedes Mac-Paket ist höchstens 200 MB groß.
- **SC-007**: Ein vollständiger Release-Lauf dauert höchstens 60 Minuten.
- **SC-008**: Je Mac-Architektur liegen mindestens zehn Fotos vor; der Entwickler findet darauf keinen Darstellungsfehler, der die Nutzung stört.

## Assumptions

- GitHub stellt für öffentliche Repos Mac-Runner beider Architekturen kostenlos bereit; Python 3.14 und das Packwerkzeug gibt es für beide.
- Die Mindestversion macOS 14.4 folgt aus der verwendeten Qt-Version.
- Die Dateisperre verhält sich wie unter Linux.
- Vorhandene Releases werden nicht ergänzt; die Mac-Pakete erscheinen ab dem nächsten Release. Der Release-Befehl ändert sich nicht.
- Analyse-Log voraussichtlich nicht betroffen, weil sich die Auswertung nicht ändert. Muss wegen FR-011 das Sperren oder Öffnen geändert werden, ist das Log (Schritte zum Öffnen) mitzuziehen.

## Out of Scope

- Signatur mit Apple-Konto, Notarisierung, Mac App Store
- Gemeinsames Paket für beide Architekturen, ZIP, Homebrew
- Verknüpfen von Dateiendungen, automatische Updates, Tastenkürzel
- macOS vor 14.4
- Tests mit weiteren Python-Versionen
