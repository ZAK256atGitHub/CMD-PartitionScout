# Feature Specification: Release für Linux

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-22

**Status**: Implemented (lokal) – erster Probebau auf GitHub und Release v0.1.0 stehen aus (T040, T041)

**Input**: User description: "Release-Workflow für CMD PartitionScout, zunächst nur für Linux (Teil des offenen Punkts „GitHub-Actions-Workflow für die Erstellung von Releases für Windows, macOS und Linux“ in docs/OFFENE_PUNKTE.md). Ein GitHub-Actions-Workflow baut ein eigenständig lauffähiges Linux-Paket der Anwendung (bringt Python, PySide6/Qt und weitere Bibliotheken mit) und veröffentlicht es als GitHub-Release. Rahmenbedingungen: Packwerkzeug muss später auch Windows und macOS können (z. B. PyInstaller, Nuitka, Briefcase; kein reines Linux-Werkzeug); Workflow von Anfang an als Matrix mit zunächst nur einem Linux-Eintrag anlegen; Bau auf älterer Ubuntu-Basis (z. B. 22.04) wegen glibc-Kompatibilität; feste Python-Version und Installation mit requirements-lock.txt (offener Punkt „Lock-Datei für die Release-Builds prüfen“); Lizenzhinweise der mitgelieferten Drittbestandteile (Python, Qt-Drittbestandteile wie zlib, libpng, FreeType, HarfBuzz usw.) als weitere Einträge im Reiter „Lizenzen“ des „Über“-Fensters (Spec 032). Konflikt klären: Laut CLAUDE.md keine Tags und Veröffentlichung nur über `python -m tools.publish an_GitHub_senden`; ein GitHub-Release braucht aber einen Tag – Auslösung festlegen (z. B. eigener Befehl in tools.publish oder manuell gestarteter Workflow, der den Tag setzt). Zu klären: Paketformat (AppImage, tar.gz oder beides), Versionsnummer (pyproject.toml 0.1.0), App-Symbol und .desktop-Datei im Paket (Symbol aus Spec 036 vorhanden). Nicht im Umfang: Windows, macOS, .ico/.icns, Dateisymbol für .dhd, Code-Signierung. Analyse-Log voraussichtlich nicht betroffen (prüfen). Feature Branch: nicht erstellt, Arbeit auf develop."

## Clarifications

### Session 2026-12-22

- Q: Wie wird ein Release ausgelöst, obwohl CLAUDE.md heute Tags verbietet? → A: Die Regel „keine Tags“ war nur vorläufig (Spec 034, spec.md: „der Pre-Push-Schutz lehnt Tags deshalb vorerst ab“) und wird mit diesem Feature aufgehoben. Ein neuer Befehl in `tools.publish` setzt den Versions-Tag auf den gesendeten `master`-Commit und pusht nur diesen Tag. Der Pre-Push-Schutz lässt genau solche Tags durch, der Workflow baut daraufhin und legt das Release an (US1, FR-001 bis FR-004).
- Q: Welches Paketformat für Linux? → A: AppImage, eine einzige ausführbare Datei mit Symbol und Desktop-Eintrag. Kein tar.gz.
- Q: Welche Version trägt das erste Release? → A: 0.1.0, wie heute in `pyproject.toml`; der Tag heißt `v0.1.0`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Entwickler veröffentlicht ein Release mit einem Befehl (Priority: P1)

Als Entwickler habe ich einen Stand mit `an_GitHub_senden` auf `master` gesendet. Jetzt möchte ich daraus mit einem einzigen Befehl ein Release machen. Der Befehl prüft, ob alles passt, setzt den Versions-Tag und sendet ihn. Danach baut GitHub das Linux-Paket und veröffentlicht es als Release auf der Projektseite.

**Why this priority**: Kern des Features. Ohne einen geregelten, geprüften Weg zum Tag gibt es kein Release, und der Pre-Push-Schutz lässt heute keinen Tag durch.

**Independent Test**: In einem Test-Klon mit einem lokalen Bare-Repo als `origin` den Befehl ausführen: Der Tag `v<Version>` entsteht auf dem gesendeten `master`-Commit und erscheint im Bare-Repo; sonst ändert sich dort nichts. Auf GitHub: nach dem Befehl für `v0.1.0` erscheint ein Lauf des Release-Workflows, der grün endet, und auf der Projektseite steht das Release „v0.1.0“ mit dem AppImage.

**Acceptance Scenarios**:

1. **Given** `master` ist gesendet (lokal und auf GitHub derselbe Commit) und für die Version aus `pyproject.toml` gibt es noch keinen Tag, **When** der Entwickler den Release-Befehl ausführt, **Then** zeigt der Befehl Version und Commit, fragt nach einer Bestätigung, setzt den Tag `v<Version>` auf diesen Commit und sendet nur diesen Tag.
2. **Given** der lokale `master` weicht vom `master` auf GitHub ab (nicht gesendet oder GitHub ist weiter), **When** der Entwickler den Befehl ausführt, **Then** bricht er mit einer deutschen Meldung ab und legt keinen Tag an.
3. **Given** der Tag `v<Version>` gibt es schon (lokal oder auf GitHub), **When** der Entwickler den Befehl ausführt, **Then** bricht er ab und sagt, dass die Version in `pyproject.toml` erhöht und der Stand neu gesendet werden muss.
4. **Given** der Tag ist auf GitHub angekommen, **When** GitHub ihn verarbeitet, **Then** startet der Release-Workflow, prüft den Stand wie die CI (`tools.check`), baut das AppImage, prüft, dass es startet, und legt ein Release `v<Version>` mit dem AppImage und einer Prüfsummendatei an.
5. **Given** eine der Prüfungen, der Bau oder der Starttest scheitert, **When** der Workflow endet, **Then** ist er rot und es entsteht **kein** Release (auch kein halbes mit fehlenden Dateien).
6. **Given** der Entwickler pusht von Hand einen Tag, der nicht dem Muster `v<MAJOR>.<MINOR>.<PATCH>` folgt, der auf einen Commit außerhalb von `master` zeigt oder der einen bestehenden Tag ändert oder löscht, **When** der Pre-Push-Schutz den Push prüft, **Then** lehnt er ihn mit einer deutschen Meldung ab.

---

### User Story 2 - Anwender lädt das AppImage herunter und startet es (Priority: P1)

Als Linux-Anwender ohne Python-Kenntnisse möchte ich CMD PartitionScout von der Release-Seite herunterladen und sofort starten, ohne Python, PySide6 oder andere Pakete zu installieren.

**Why this priority**: Der eigentliche Nutzen für Anwender; gleichrangig mit US1, denn ein Release ohne lauffähiges Paket nützt niemandem.

**Independent Test**: Das AppImage aus dem Release auf einem frischen System ohne Python-Entwicklungsumgebung herunterladen (mindestens auf dem System des Entwicklers und in einer Ubuntu-22.04-Umgebung), ausführbar machen und starten; ein Testabbild öffnen und die Ansichten prüfen.

**Acceptance Scenarios**:

1. **Given** ein gängiges Linux-System mit grafischer Oberfläche (X11 oder Wayland), das mindestens so neu ist wie Ubuntu 22.04, **When** der Anwender das AppImage ausführbar macht und startet, **Then** öffnet sich das Hauptfenster mit dem App-Symbol, ohne dass etwas nachinstalliert werden muss.
2. **Given** die Anwendung läuft aus dem AppImage, **When** der Anwender ein DHD-Abbild öffnet, **Then** verhält sie sich genauso wie die aus dem Quelltext installierte Fassung (Laufwerke, Partitionen, Grafik, Analyse-Log).
3. **Given** die Anwendung läuft aus dem AppImage, **When** der Anwender „Hilfe“ → „Über CMD PartitionScout“ öffnet, **Then** steht dort die Version des Releases (z. B. 0.1.0), nicht „unbekannt“.
4. **Given** der Anwender bindet das AppImage in sein Menü ein (z. B. mit einem AppImage-Integrationswerkzeug), **When** er das Menü öffnet, **Then** erscheint „CMD PartitionScout“ mit dem App-Symbol.
5. **Given** auf dem System fehlt FUSE, **When** der Anwender das AppImage startet, **Then** findet er in der README, wie er es trotzdem startet.

---

### User Story 3 - Lizenzhinweise für alles Mitgelieferte (Priority: P2)

Als Anwender des AppImage möchte ich im Reiter „Lizenzen“ des „Über“-Fensters die Lizenzen aller Bestandteile finden, die das Paket mitbringt: Python, die Drittbestandteile von Qt und weitere Bibliotheken. Als Entwickler möchte ich damit die Bedingungen dieser Lizenzen erfüllen.

**Why this priority**: Rechtlich nötig, bevor Pakete verteilt werden; der Dialog und die Hinweise für Qt bestehen schon (Spec 032), es kommen nur Einträge dazu.

**Independent Test**: Das AppImage starten, „Über“ → „Lizenzen“: Jeder Bestandteil aus der Bestandsliste des Pakets steht mit Name, Version (soweit bekannt), Lizenz, Bezugsquelle und vollständigem Lizenztext darin, ohne Internetverbindung. In der aus dem Quelltext installierten Fassung ist die Liste unverändert gegenüber heute.

**Acceptance Scenarios**:

1. **Given** die Anwendung läuft aus dem AppImage, **When** der Anwender den Reiter „Lizenzen“ öffnet, **Then** stehen dort zusätzlich zu den bisherigen Einträgen Python und jeder weitere mitgelieferte Bestandteil, jeweils mit vollständigem Lizenztext.
2. **Given** die Anwendung läuft aus dem Quelltext (pip), **When** der Anwender den Reiter „Lizenzen“ öffnet, **Then** ist die Liste dieselbe wie vor diesem Feature.
3. **Given** ein neuer Bau bringt einen Bestandteil mit, der in der Bestandsliste fehlt, **When** der Workflow das Paket prüft, **Then** endet er rot und nennt den Bestandteil, statt ein Paket mit unvollständigen Hinweisen zu veröffentlichen.

---

### User Story 4 - Dokumentation und Regeln passen zum neuen Stand (Priority: P3)

Als Besucher der Projektseite möchte ich in der README lesen, wo ich das AppImage herunterlade und wie ich es starte. Als Entwickler möchte ich in `docs/VEROEFFENTLICHEN.md` den Ablauf eines Releases finden, und CLAUDE.md soll die neue Regel zu Tags nennen.

**Why this priority**: Ergänzt das Feature; das Release funktioniert auch ohne.

**Independent Test**: `README.md`, `README.de.md`, `docs/VEROEFFENTLICHEN.md`, `CLAUDE.md` und `docs/OFFENE_PUNKTE.md` lesen; alle beschreiben Release und Tags übereinstimmend.

**Acceptance Scenarios**:

1. **Given** die README (beide Sprachen), **When** ein Leser den Abschnitt zur Installation liest, **Then** findet er den Download des AppImage für Linux (Link auf die Release-Seite), die Schritte zum Starten, die Mindestanforderung und den Hinweis zu FUSE; die Installation aus dem Quelltext bleibt beschrieben.
2. **Given** `docs/VEROEFFENTLICHEN.md`, **When** der Entwickler ein Release machen will, **Then** findet er die Schritte (Version erhöhen, senden, Release-Befehl, Workflow prüfen) und was bei einem roten Lauf zu tun ist.
3. **Given** CLAUDE.md, **When** Claude die Git-Regeln liest, **Then** steht dort: Tags nur über den Release-Befehl und nur auf ausdrücklichen Wunsch des Entwicklers; sonst weiterhin keine Tags.
4. **Given** `docs/OFFENE_PUNKTE.md`, **When** das Feature fertig ist, **Then** vermerkt der Punkt „Release-Workflow“, dass Linux erledigt ist und Windows und macOS offen bleiben, und der Punkt zur Lock-Datei vermerkt die feste Python-Version für die Release-Builds.

---

### Edge Cases

- Version in `pyproject.toml` ist kein gültiges `MAJOR.MINOR.PATCH` (z. B. „0.1“ oder „0.1.0-beta“): Der Release-Befehl bricht ab.
- Der Tag passt nicht zur Version im getaggten Commit (z. B. von Hand gesetzt): Der Workflow endet rot, bevor er baut.
- Der Workflow wird für denselben Tag erneut gestartet (z. B. von Hand nach einem Fehler bei GitHub): Gibt es das Release schon vollständig, ändert er nichts; gibt es keins, legt er es an. Ein bestehendes Release wird nie überschrieben.
- Ein Release erweist sich nachträglich als fehlerhaft: Der Tag wird nicht verschoben; behoben wird mit einer neuen Version (z. B. 0.1.1).
- Kein Netz oder keine Anmeldung beim Senden des Tags: Der Befehl meldet den Fehler und nimmt den lokalen Tag zurück, damit ein zweiter Versuch sauber startet.
- Das System des Anwenders ist älter als Ubuntu 22.04 (ältere C-Bibliothek): Das AppImage startet nicht; die README nennt die Mindestanforderung.
- Wayland ohne XWayland bzw. X11: Das Paket bringt die Qt-Anbindung für beide mit.
- Die Prüfung auf private Daten (Spec 033/034) prüft auch die neuen Dateien (Workflow, Bestandsliste, Lizenztexte); sie darf keine Funde auslösen.
- Der Pre-Push-Schutz bleibt für alles andere unverändert streng: andere Branches, `--all`, Löschen und Force-Push werden weiter abgelehnt.

## Requirements *(mandatory)*

### Functional Requirements

**Auslösen (Release-Befehl und Pre-Push-Schutz)**

- **FR-001**: `tools.publish` MUST einen neuen Befehl zum Erstellen eines Releases haben. Er MUST die Version aus `pyproject.toml` des lokalen `master` lesen, prüfen, dass sie dem Muster `MAJOR.MINOR.PATCH` folgt, dass der lokale `master` mit dem `master` auf GitHub übereinstimmt und dass der Tag `v<Version>` weder lokal noch auf GitHub existiert. Scheitert eine Prüfung, MUST er mit einer deutschen Meldung abbrechen, ohne einen Tag anzulegen.
- **FR-002**: Nach bestandenen Prüfungen MUST der Befehl Version und Commit anzeigen und eine Bestätigung verlangen; danach MUST er einen kommentierten Tag `v<Version>` auf den `master`-Commit setzen und **nur diesen Tag** senden, ohne Force. Scheitert das Senden, MUST er den lokalen Tag wieder entfernen.
- **FR-003**: Der Pre-Push-Schutz MUST zusätzlich zu den heute erlaubten Pushs das Neuanlegen eines Tags erlauben, der dem Muster `v<MAJOR>.<MINOR>.<PATCH>` folgt und auf einen Commit zeigt, der schon auf dem `master` von GitHub liegt. Ändern oder Löschen von Tags, andere Tag-Namen und alle heute abgelehnten Pushs MUST er weiterhin ablehnen.
- **FR-004**: `an_GitHub_senden` MUST unverändert nur `master` und keine Tags senden.

**Bauen und veröffentlichen (Workflow)**

- **FR-005**: Das Repo MUST einen Release-Workflow für GitHub Actions enthalten, der beim Ankommen eines Tags `v<MAJOR>.<MINOR>.<PATCH>` startet und sich zusätzlich von Hand starten lässt: mit einem bestehenden Tag wie beim Ankommen des Tags, ohne Tag als Probebau des aktuellen `master`, der prüft, baut und das AppImage nur als Ergebnis des Laufs ablegt, aber **kein** Release anlegt. Andere Auslöser MUST NOT vorhanden sein.
- **FR-006**: Der Workflow MUST die Zielsysteme als Matrix beschreiben, mit zunächst genau einem Eintrag für Linux, sodass Windows und macOS später als weitere Einträge dazukommen können. Das gewählte Packwerkzeug MUST auch Windows und macOS unterstützen.
- **FR-007**: Der Linux-Bau MUST auf Ubuntu 22.04 laufen, mit einer festen Python-Version, und die Abhängigkeiten MUST aus `requirements-lock.txt` installiert werden.
- **FR-008**: Vor dem Bau MUST der Workflow prüfen, dass der Tag zur Version in `pyproject.toml` des getaggten Commits passt, und `python -m tools.check` ausführen; scheitert eines, MUST er ohne Bau rot enden.
- **FR-009**: Der Workflow MUST ein AppImage bauen, das Python, PySide6/Qt und alle weiteren zur Laufzeit nötigen Bibliotheken außer der C-Bibliothek des Systems mitbringt, samt App-Symbol (Spec 036) und Desktop-Eintrag mit dem Desktop-Namen `cmd-partitionscout`. Der Dateiname MUST Programmname, Version und Architektur enthalten (z. B. `CMD-PartitionScout-0.1.0-x86_64.AppImage`).
- **FR-010**: Der Workflow MUST das gebaute AppImage einmal ohne Bildschirm starten und prüfen, dass die Anwendung bis zum Hauptfenster kommt und sich ohne Fehler beendet; scheitert das, MUST er rot enden.
- **FR-011**: Erst wenn Prüfungen, Bau und Starttest erfolgreich sind, MUST der Workflow ein GitHub-Release mit dem Namen `v<Version>` anlegen, mit dem AppImage, einer Datei mit SHA-256-Prüfsummen und einem kurzen deutschen und englischen Text zu Version und Start. Ein bestehendes Release MUST NOT überschrieben werden.
- **FR-012**: Schreibrechte auf das Repo MUST nur der Schritt haben, der das Release anlegt; alle anderen Schritte haben nur Leserechte. Außer dem von GitHub bereitgestellten Zugang des Workflows MUST er keine Geheimnisse nutzen.

**Anwendung im Paket**

- **FR-013**: Läuft die Anwendung aus dem AppImage, MUST das „Über“-Fenster die Version des Releases anzeigen.
- **FR-014**: Läuft die Anwendung aus dem AppImage, MUST der Reiter „Lizenzen“ zusätzlich jeden mitgelieferten Bestandteil (mindestens Python, die Drittbestandteile von Qt, die Laufzeit von AppImage und das Startprogramm des Packwerkzeugs) mit Name, Version soweit bekannt, Lizenz, Bezugsquelle und vollständigem Lizenztext zeigen, ohne Internetverbindung. In der aus dem Quelltext installierten Fassung MUST die Liste unverändert bleiben.
- **FR-015**: Das Projekt MUST eine Bestandsliste der mitgelieferten Bestandteile enthalten; der Workflow MUST prüfen, dass jede mitgelieferte Bibliothek darin abgedeckt ist, und sonst rot enden.
- **FR-016**: Die mitgelieferten Qt-Bibliotheken MUST im Paket als eigene, austauschbare Dateien vorliegen (Bedingung der LGPL v3).

**Tests und Dokumentation**

- **FR-017**: Automatische Tests MUST den Release-Befehl (Prüfungen, Abbrüche, Zurücknehmen des Tags) und die neuen Regeln des Pre-Push-Schutzes mit einem lokalen Bare-Repo abdecken, ohne Netz.
- **FR-018**: Ein automatischer Test MUST sicherstellen, dass der Release-Workflow mit der Lock-Datei installiert, `python -m tools.check` aufruft und auf Ubuntu 22.04 baut.
- **FR-019**: `README.md` und `README.de.md` MUST gemeinsam um Download und Start des AppImage ergänzt werden; `docs/VEROEFFENTLICHEN.md` MUST den Release-Ablauf beschreiben; CLAUDE.md MUST die Regel zu Tags nach US4 Szenario 3 enthalten; `docs/OFFENE_PUNKTE.md` MUST nach US4 Szenario 4 angepasst werden.
- **FR-020**: Der neue Stand MUST die Prüfung auf private Daten (`python -m tools.publish check`) ohne Funde bestehen.

### Key Entities

- **Version**: `MAJOR.MINOR.PATCH` aus `pyproject.toml`; einzige Quelle für Tag, Release-Name, Dateiname und Anzeige im „Über“-Fenster.
- **Versions-Tag**: `v<Version>`, kommentiert, zeigt auf einen Commit von `master`; wird nie verschoben oder gelöscht.
- **Release**: Eintrag auf der Release-Seite von GitHub mit AppImage, Prüfsummendatei und kurzem Text; entsteht nur vollständig.
- **AppImage**: eigenständig lauffähiges Linux-Paket mit Anwendung, Python, Qt, Symbol und Desktop-Eintrag.
- **Bestandsliste**: Verzeichnis der mitgelieferten Bestandteile mit Name, Version, Lizenz, Bezugsquelle und Lizenztext; Grundlage für den Reiter „Lizenzen“ und die Prüfung im Workflow.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Nach dem Release-Befehl für `v0.1.0` steht auf der Projektseite innerhalb von 30 Minuten das Release mit AppImage und Prüfsummendatei.
- **SC-002**: Vom Klick auf den Download bis zum offenen Hauptfenster braucht ein Anwender höchstens drei Schritte (herunterladen, ausführbar machen, starten) und muss nichts nachinstallieren.
- **SC-003**: Das AppImage startet und öffnet ein Testabbild auf mindestens zwei verschiedenen Systemen: dem System des Entwicklers und einer Umgebung mit Ubuntu 22.04.
- **SC-004**: Für 100 % der Bestandteile im Paket steht ein Eintrag mit Lizenztext im Reiter „Lizenzen“.
- **SC-005**: Ein absichtlich fehlerhafter Versuch (falscher Tag-Name, Tag auf einen Commit außerhalb von `master`, Tag passt nicht zur Version) führt in 100 % der Fälle zu einer Ablehnung bzw. einem roten Lauf ohne Release.
- **SC-006**: Das AppImage ist höchstens 200 MB groß.

## Assumptions

- Entscheidungen des Entwicklers vom 22.12.2026: zunächst nur Linux; Auslösung über einen neuen Befehl in `tools.publish`, der den Tag setzt und sendet; Format AppImage; erste Version 0.1.0.
- Die Regel „keine Tags“ (CLAUDE.md, `docs/VEROEFFENTLICHEN.md`, Pre-Push-Schutz) war in Spec 034 ausdrücklich vorläufig bis zum Release-Feature; dieses Feature ersetzt sie durch „Tags nur über den Release-Befehl“.
- Nur die Architektur x86_64; ARM (aarch64) ist nicht im Umfang.
- Die feste Python-Version für den Bau ist die der Lock-Datei (heute 3.14), sofern sie auf Ubuntu 22.04 verfügbar ist; sonst legt der Plan eine andere fest und prüft die Lock-Datei dafür.
- Das Release enthält nur das AppImage und die Prüfsummendatei; den Quelltext stellt GitHub ohnehin als Archiv zum Tag bereit.
- Der Text des Releases ist kurz und fest (Version, Start, Link zur README); ein Änderungsprotokoll (CHANGELOG) ist nicht im Umfang.
- Der Workflow prüft die Projektseite nicht auf eine grüne CI, sondern führt `tools.check` selbst aus; das deckt denselben Stand ab.
- Analyse-Log nicht betroffen: Die Auswertung ändert sich nicht. Das „Über“-Fenster (Version, Lizenzen) gehört nicht zum Log.

## Out of Scope

- Pakete für Windows und macOS samt `.ico`/`.icns` (offener Punkt bleibt; die Matrix ist dafür vorbereitet)
- CI unter Windows und macOS (eigener offener Punkt)
- Dateisymbol und Dateizuordnung für `.dhd`
- Code-Signierung, Signaturen für das AppImage, automatische Updates (AppImageUpdate, zsync)
- Andere Linux-Formate (tar.gz, Flatpak, Snap, deb, rpm)
- Installation des Desktop-Eintrags durch die Anwendung selbst
