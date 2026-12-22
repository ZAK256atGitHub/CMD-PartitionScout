# Feature Specification: Linux-Release zusätzlich als tar.gz und für arm64

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-22

**Status**: Implemented (22.12.2026) – Probebau auf GitHub grün; arm64 von Hand und das nächste Release offen

**Input**: User description: "Zusätzliches Linux-Release als tar.gz für x86_64 und arm64 (Erweiterung von Spec 038 „release-linux“). Der Release-Workflow (.github/workflows/release.yml, tools/release) baut bisher nur ein AppImage für x86_64 (Spec 038: „Kein tar.gz“, „ARM (aarch64) ist nicht im Umfang“). Neu: zusätzlich je ein tar.gz-Archiv der eigenständig lauffähigen Anwendung (PyInstaller-Ordner mit Python, PySide6/Qt, Lizenzhinweisen, Symbol und .desktop-Datei) für x86_64 und für arm64 (aarch64), beide als Dateien desselben GitHub-Releases. Bau-Matrix um einen arm64-Eintrag erweitern (z. B. GitHub-Runner ubuntu-22.04-arm, glibc 2.35 wie bisher). Zu klären: ob es für arm64 auch ein AppImage geben soll, Dateinamen und Ordnerstruktur im Archiv (oberster Ordner mit Version), Start und Desktop-Integration aus dem Archiv (Startskript/Anleitung im README), Bestandsprüfung (bestand_pruefen) und Starttest (CMD_PS_SELBSTTEST) für beide Architekturen, Prüfsummen, Release-Notizen und README/README.de.md/docs/VEROEFFENTLICHEN.md anpassen, Tests in tests/test_release_workflow.py. Nicht im Umfang: Windows, macOS, Flatpak/Snap/deb/rpm, Code-Signierung. Analyse-Log voraussichtlich nicht betroffen (prüfen). Feature Branch: nicht erstellt, Arbeit auf develop."

## Clarifications

### Session 2026-12-22

- Q: Gibt es für arm64 auch ein AppImage oder nur das tar.gz? → A: Beide Architekturen bekommen dasselbe: je ein AppImage und je ein tar.gz. Ein Release hat damit vier Programmdateien und eine Prüfsummendatei.
- Q: Wie bindet ein Anwender das tar.gz in sein Startmenü ein? → A: Mit einem beiliegenden Skript, das Desktop-Eintrag und Symbol im Benutzerordner anlegt und auch wieder entfernen kann, ohne Administratorrechte.
- Q (Plan, 22.12.2026): Qt for Python 6.12.1 (Lock-Datei) gibt es für arm64 nur für glibc 2.39 oder neuer; worauf wird arm64 gebaut? → A: auf Ubuntu 24.04 (arm64). Mindestanforderung für arm64 ist damit glibc 2.39 (z. B. Ubuntu 24.04, Debian 13 bzw. Raspberry Pi OS auf Basis von Debian 13, Fedora 40 und neuer); x86_64 bleibt bei Ubuntu 22.04 bzw. glibc 2.35.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Anwender mit ARM-Rechner startet die Anwendung (Priority: P1)

Als Linux-Anwender auf einem 64-Bit-ARM-Rechner (z. B. Raspberry Pi 4/5 mit aktuellem 64-Bit-System, ARM-Notebook) möchte ich CMD PartitionScout von der Release-Seite herunterladen und starten, ohne etwas zu installieren, genauso wie Anwender auf x86_64.

**Why this priority**: Bisher können ARM-Anwender die Anwendung nur aus dem Quelltext starten; das ist der größte neue Nutzen.

**Independent Test**: Das arm64-AppImage und das arm64-tar.gz aus einem Probebau auf einem arm64-System (mindestens Ubuntu 24.04 oder gleichwertig) herunterladen, starten und ein Testabbild öffnen.

**Acceptance Scenarios**:

1. **Given** ein 64-Bit-ARM-Linux mit grafischer Oberfläche, mindestens so neu wie Ubuntu 24.04 (glibc 2.39), **When** der Anwender das arm64-AppImage ausführbar macht und startet, **Then** öffnet sich das Hauptfenster mit App-Symbol, ohne Nachinstallation.
2. **Given** dasselbe System, **When** der Anwender das arm64-tar.gz entpackt und das Programm im entpackten Ordner startet, **Then** öffnet sich das Hauptfenster ebenso.
3. **Given** die Anwendung läuft auf arm64, **When** der Anwender ein DHD-Abbild öffnet und „Über“ aufruft, **Then** verhält sie sich wie auf x86_64 (Ansichten, Analyse-Log, Version, Reiter „Lizenzen“ vollständig).

---

### User Story 2 - Anwender nutzt das tar.gz statt des AppImage (Priority: P1)

Als Linux-Anwender, der kein AppImage nutzen kann oder will (z. B. kein FUSE, Richtlinien gegen AppImages, Wunsch nach einem normalen Programmordner), möchte ich ein Archiv herunterladen, entpacken, starten und auf Wunsch mit einem Befehl ins Startmenü einbinden.

**Why this priority**: Das ist das neue Format selbst; gleichrangig mit US1.

**Independent Test**: Das x86_64-tar.gz entpacken, das Programm starten, das beiliegende Skript zum Einbinden ausführen, im Startmenü „CMD PartitionScout“ mit Symbol finden und starten; danach mit dem Skript wieder entfernen und prüfen, dass kein Eintrag zurückbleibt.

**Acceptance Scenarios**:

1. **Given** das Archiv `CMD-PartitionScout-<Version>-<Architektur>.tar.gz`, **When** der Anwender es entpackt, **Then** entsteht genau ein Ordner `CMD-PartitionScout-<Version>-<Architektur>/`, darin das startbare Programm, die Datei mit den Lizenzhinweisen, Desktop-Eintrag, Symbol, das Skript zum Einbinden und eine kurze Anleitung.
2. **Given** der entpackte Ordner, **When** der Anwender das Programm darin startet (auch aus einem Pfad mit Leerzeichen), **Then** öffnet sich das Hauptfenster.
3. **Given** der entpackte Ordner, **When** der Anwender das Skript zum Einbinden ohne Administratorrechte ausführt, **Then** steht „CMD PartitionScout“ mit App-Symbol im Startmenü und startet das Programm aus diesem Ordner.
4. **Given** die Einbindung besteht, **When** der Anwender das Skript mit der Option zum Entfernen ausführt, **Then** sind Desktop-Eintrag und Symbol wieder entfernt; der Programmordner bleibt unberührt.
5. **Given** der Anwender verschiebt den Ordner nach dem Einbinden, **When** er das Skript im neuen Ordner erneut ausführt, **Then** zeigt der Menüeintrag auf den neuen Ort (der alte Eintrag wird ersetzt, nicht verdoppelt).

---

### User Story 3 - Entwickler veröffentlicht alle vier Pakete mit demselben Befehl (Priority: P2)

Als Entwickler möchte ich weiterhin mit dem einen Release-Befehl (Spec 038) ein Release anstoßen; der Workflow baut und prüft jetzt alle vier Pakete und veröffentlicht sie gemeinsam, oder gar keines.

**Why this priority**: Der Ablauf besteht schon; er wird nur breiter. Ohne ihn gibt es aber keine neuen Pakete auf der Release-Seite.

**Independent Test**: Probebau von Hand starten: Der Lauf baut auf beiden Architekturen, prüft Bestand und Start je Paket und legt alle vier Pakete samt einer gemeinsamen Prüfsummendatei als Ergebnis ab. Mit einem Tag entsteht ein Release mit genau diesen Dateien.

**Acceptance Scenarios**:

1. **Given** ein neuer Versions-Tag, **When** der Workflow läuft, **Then** baut er für x86_64 und arm64 je ein AppImage und ein tar.gz, prüft je Architektur die Bestandsliste und startet jedes der vier Pakete einmal ohne Bildschirm.
2. **Given** alle Prüfungen sind grün, **When** das Release angelegt wird, **Then** enthält es die vier Pakete und **eine** Datei `SHA256SUMS`, die alle vier Pakete abdeckt.
3. **Given** der Bau, die Bestandsprüfung oder ein Starttest einer Architektur scheitert, **When** der Workflow endet, **Then** ist er rot und es entsteht kein Release, auch nicht mit den Paketen der anderen Architektur.
4. **Given** der Text des Releases, **When** ein Anwender ihn liest, **Then** erfährt er (deutsch und englisch), welche Datei er für welche Architektur und welches Format braucht und wie er sie startet.

---

### User Story 4 - Dokumentation passt zum neuen Stand (Priority: P3)

Als Besucher der Projektseite möchte ich in der README lesen, welches Paket ich wähle und wie ich es starte; als Entwickler möchte ich in `docs/VEROEFFENTLICHEN.md` den erweiterten Ablauf finden.

**Why this priority**: Ergänzt das Feature; die Pakete funktionieren auch ohne.

**Independent Test**: `README.md`, `README.de.md`, `docs/VEROEFFENTLICHEN.md` und `docs/OFFENE_PUNKTE.md` lesen; alle nennen dieselben vier Pakete und denselben Ablauf.

**Acceptance Scenarios**:

1. **Given** die README (beide Sprachen), **When** ein Leser den Abschnitt zur Installation liest, **Then** findet er die Wahl der Architektur (mit einem Befehl, um sie herauszufinden), Download und Start von AppImage und tar.gz, das Einbinden ins Menü und das Prüfen der Prüfsummen.
2. **Given** `docs/VEROEFFENTLICHEN.md`, **When** der Entwickler ein Release machen will, **Then** findet er, dass ein Lauf vier Pakete baut, und was bei einem roten Lauf einer einzelnen Architektur zu tun ist.

---

### Edge Cases

- Anwender lädt die falsche Architektur herunter: Das Programm startet nicht; die README nennt den Befehl, mit dem man die Architektur herausfindet (`uname -m`), und die Zuordnung `x86_64`/`aarch64` zu den Dateinamen.
- ARM-Systeme mit älterer C-Bibliothek als glibc 2.39 (z. B. Debian 12 bzw. Raspberry Pi OS „bookworm“, Ubuntu 22.04 auf arm64): Die arm64-Pakete starten dort nicht; die README nennt die Mindestanforderung je Architektur.
- 32-Bit-ARM-Systeme (armhf, z. B. Raspberry Pi OS 32 Bit): nicht unterstützt; die README sagt das.
- Die Bibliotheken des Systems unterscheiden sich zwischen den Architekturen (z. B. bringt der arm64-Bau Bibliotheken mit, die der x86_64-Bau nicht braucht): Die Bestandsprüfung gilt je Architektur; fehlt ein Eintrag, endet der Lauf rot und nennt die Bibliothek.
- Das Archiv wird mit einem Werkzeug entpackt, das Rechte nicht übernimmt: Die Anleitung im Archiv nennt `tar -xzf` als Weg; das Programm und das Skript sind im Archiv als ausführbar gespeichert.
- Das Skript zum Einbinden findet keinen Ordner für Benutzer-Desktop-Einträge: Es legt ihn an (nach XDG-Standard, Vorgabe `~/.local/share`), oder es nutzt `XDG_DATA_HOME`, falls gesetzt.
- Ein früheres AppImage ist schon mit einem Werkzeug wie Gear Lever eingebunden: Das Skript ersetzt nur seinen eigenen Eintrag; doppelte Menüeinträge aus verschiedenen Quellen liegen in der Verantwortung des Anwenders (Hinweis in der README).
- Ein arm64-Runner ist bei GitHub gerade nicht verfügbar oder der Lauf bricht dort ab: kein Release (US3 Szenario 3); der Lauf lässt sich für denselben Tag von Hand neu starten (Spec 038, Edge Cases).
- Neu gestarteter Lauf für einen Tag, dessen Release schon veröffentlicht ist: unverändert, nichts wird geändert (Spec 038).

## Requirements *(mandatory)*

### Functional Requirements

**Pakete**

- **FR-001**: Der Release-Workflow MUST für jede Architektur x86_64 und arm64 (aarch64) ein AppImage und ein tar.gz-Archiv bauen. Die Dateinamen MUST dem Muster `CMD-PartitionScout-<Version>-<Architektur>.AppImage` bzw. `….tar.gz` folgen, mit `x86_64` bzw. `aarch64` als Architektur.
- **FR-002**: Das tar.gz MUST genau einen obersten Ordner `CMD-PartitionScout-<Version>-<Architektur>/` enthalten, darin die eigenständig lauffähige Anwendung (dieselbe wie im AppImage derselben Architektur), Desktop-Eintrag, App-Symbol, das Skript zum Einbinden und eine kurze Anleitung (deutsch und englisch). Programm und Skript MUST im Archiv als ausführbar gespeichert sein.
- **FR-003**: Die Pakete für x86_64 MUST auf Ubuntu 22.04 (Mindestanforderung glibc 2.35), die für arm64 auf Ubuntu 24.04 arm64 (Mindestanforderung glibc 2.39) gebaut werden, beide mit derselben festen Python-Version und der Lock-Datei wie bisher. README und Text des Releases MUST die Mindestanforderung je Architektur nennen.
- **FR-004**: Läuft die Anwendung aus einem der neuen Pakete, MUST sie dieselbe Version und dieselben Lizenzhinweise im „Über“-Fenster zeigen wie das AppImage (Spec 038 FR-013, FR-014).

**Einbinden ins Menü**

- **FR-005**: Das Skript zum Einbinden MUST ohne Administratorrechte einen Desktop-Eintrag (Desktop-Name `cmd-partitionscout`, wie beim AppImage) und das App-Symbol im Datenordner des Benutzers nach XDG-Standard anlegen; der Eintrag MUST das Programm im Ordner starten, aus dem das Skript ausgeführt wurde, auch wenn der Pfad Leerzeichen enthält.
- **FR-006**: Erneutes Ausführen MUST den bestehenden Eintrag ersetzen statt einen zweiten anzulegen. Mit einer Option zum Entfernen MUST das Skript genau die von ihm angelegten Dateien wieder löschen und nichts sonst.
- **FR-007**: Das Skript MUST seine Meldungen auf Deutsch ausgeben, wenn die Systemsprache Deutsch ist, sonst auf Englisch, und bei einem Fehler mit einem Rückgabewert ungleich 0 enden.

**Prüfen und veröffentlichen**

- **FR-008**: Der Workflow MUST die Bestandsprüfung (Spec 038 FR-015) für jede Architektur ausführen; fehlt für eine mitgelieferte Bibliothek ein Eintrag, MUST er rot enden. Die Bestandsliste MUST die Bestandteile beider Architekturen abdecken.
- **FR-009**: Der Workflow MUST jedes der vier Pakete einmal ohne Bildschirm starten (Selbsttest wie Spec 038 FR-010), auf einem System seiner Architektur; scheitert einer, MUST er rot enden.
- **FR-010**: Das Release MUST erst angelegt werden, wenn alle Bauten und Prüfungen beider Architekturen grün sind; es MUST die vier Pakete und genau eine Datei `SHA256SUMS` enthalten, die alle vier abdeckt. Die übrigen Regeln aus Spec 038 (kein halbes Release, kein Überschreiben, Probebau ohne Release, Schreibrechte nur beim Veröffentlichen) MUST unverändert gelten.
- **FR-011**: Der Text des Releases MUST deutsch und englisch nennen, welche Datei zu welcher Architektur und welchem Format gehört, und kurz den Start beider Formate beschreiben.
- **FR-012**: Die Matrix MUST erweiterbar bleiben (Windows und macOS später als weitere Einträge, Spec 038 FR-006).

**Tests und Dokumentation**

- **FR-013**: Automatische Tests MUST sicherstellen, dass der Workflow x86_64 auf Ubuntu 22.04 und arm64 auf Ubuntu 24.04 arm64 baut, je Architektur Bestand und Start aller Pakete prüft und eine gemeinsame `SHA256SUMS` erzeugt; außerdem den Aufbau des tar.gz (oberster Ordner, Inhalt, Ausführrechte) und das Skript zum Einbinden (Anlegen, Ersetzen, Entfernen in einem Test-Ordner, ohne den echten Benutzerordner zu berühren).
- **FR-014**: `README.md` und `README.de.md` MUST gemeinsam nach US4 Szenario 1 ergänzt werden; `docs/VEROEFFENTLICHEN.md` nach US4 Szenario 2; `docs/OFFENE_PUNKTE.md` MUST einen erledigten Punkt für dieses Feature enthalten.
- **FR-015**: Der neue Stand MUST `python -m tools.check` und die Prüfung auf private Daten (`python -m tools.publish check`) ohne Funde bestehen.

### Key Entities

- **Paket**: eine Programmdatei des Releases, bestimmt durch Format (AppImage oder tar.gz) und Architektur (x86_64 oder aarch64); vier Pakete je Release.
- **Archiv-Ordner**: oberster Ordner des tar.gz mit Programm, Lizenzhinweisen, Desktop-Eintrag, Symbol, Skript und Anleitung.
- **Skript zum Einbinden**: legt Desktop-Eintrag und Symbol im Benutzerordner an, ersetzt oder entfernt sie.
- **Prüfsummendatei**: eine `SHA256SUMS` je Release über alle vier Pakete.
- **Bestandsliste**: wie Spec 038, deckt jetzt beide Architekturen ab.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Das nächste Release enthält vier Pakete und eine Prüfsummendatei; `sha256sum -c SHA256SUMS` meldet für alle vier „OK“.
- **SC-002**: Vom Download des tar.gz bis zum offenen Hauptfenster braucht ein Anwender höchstens drei Schritte (herunterladen, entpacken, starten); das Einbinden ins Menü ist ein weiterer Schritt.
- **SC-003**: Jedes der vier Pakete startet und öffnet ein Testabbild auf mindestens einem System seiner Architektur (x86_64: System des Entwicklers; arm64: ein ARM-System oder eine arm64-Umgebung, z. B. VM oder Raspberry Pi).
- **SC-004**: Für 100 % der mitgelieferten Bestandteile beider Architekturen steht ein Eintrag mit Lizenztext im Reiter „Lizenzen“.
- **SC-005**: Ein Lauf des Release-Workflows mit allen vier Paketen dauert höchstens 45 Minuten.
- **SC-006**: Jedes Paket ist höchstens 200 MB groß.
- **SC-007**: Nach Einbinden und Entfernen mit dem Skript bleibt im Benutzerordner keine vom Skript angelegte Datei zurück.

## Assumptions

- Entscheidungen des Entwicklers vom 22.12.2026: tar.gz zusätzlich zum AppImage; arm64 bekommt beide Formate; Einbinden ins Menü über ein beiliegendes Skript.
- GitHub stellt für öffentliche Repos Linux-Runner mit arm64 (Ubuntu 24.04) kostenlos bereit.
- Die feste Python-Version (3.14) gibt es für Linux arm64 auf Ubuntu 24.04; Qt for Python 6.12.1 für arm64 erst ab glibc 2.39 (deshalb Ubuntu 24.04).
- Das AppImage-Werkzeug und die AppImage-Laufzeit gibt es auch für aarch64 mit festen Prüfsummen, wie heute für x86_64.
- Die Release-Befehle in `tools.publish` (Tag setzen und senden) ändern sich nicht.
- Das bestehende Release `v0.1.0` wird nicht nachträglich ergänzt; die neuen Pakete erscheinen ab dem nächsten Release (Version erhöhen).
- Analyse-Log nicht betroffen: Die Auswertung ändert sich nicht; Pakete, Skript und „Über“-Fenster gehören nicht zum Log.

## Out of Scope

- Windows und macOS, CI auf diesen Systemen
- 32-Bit-Systeme (i386, armhf) und weitere Architekturen (z. B. riscv64)
- Flatpak, Snap, deb, rpm
- Code-Signierung, Signaturen, automatische Updates
- Nachträgliches Ergänzen des Releases `v0.1.0`
- Ein Installationsprogramm, das Dateien systemweit (z. B. nach `/opt` oder `/usr`) installiert
