# Feature Specification: Prüfungen auf GitHub (CI)

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-21

**Status**: Implemented

**Input**: User description: "CI-Workflow auf GitHub Actions, der bei Push auf master und manuell (workflow_dispatch) `python -m tools.check` unter Linux mit Python 3.14 ausführt; Installation mit `pip install -e ".[dev]" -c requirements-lock.txt`; Qt ohne Bildschirm (QT_QPA_PLATFORM=offscreen); Windows/macOS und weitere Python-Versionen ausdrücklich außerhalb des Umfangs (Entscheidung des Entwicklers vom 21.12.2026). Kein Feature-Branch (Feature Branch: nicht erstellt), Arbeit auf develop. Analyse-Log ist nicht betroffen. Ordnername specs/035-ci-pruefungen."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Jeder gesendete Stand wird auf GitHub geprüft (Priority: P1)

Als Entwickler sende ich fertige Stände mit `an_GitHub_senden` auf `master`. Danach soll GitHub den Stand auf einem frischen System installieren und alle Prüfungen des Projekts ausführen (Linter, Typprüfung, Tests), genau so, wie sie lokal mit `python -m tools.check` laufen. Das Ergebnis sehe ich auf der Projektseite.

**Why this priority**: Kern des Features. Bisher läuft die Prüfung nur im lokalen `.venv`, das über Wochen gewachsen ist. Ob der veröffentlichte Stand auf einem leeren System mit den festgelegten Versionen installierbar ist und die Prüfungen besteht, weiß heute niemand.

**Independent Test**: Den Stand mit dem Workflow senden; auf GitHub erscheint zum neuen `master`-Commit genau ein Lauf, der grün endet. Getrennt davon einen Stand mit absichtlich fehlschlagendem Test in einem Test-Repo (Fork oder eigenes Repo) pushen: der Lauf endet rot und nennt im Protokoll den Test.

**Acceptance Scenarios**:

1. **Given** ein neuer Commit kommt per Push auf `master`, **When** GitHub den Push verarbeitet, **Then** startet automatisch genau ein Prüflauf für diesen Commit.
2. **Given** ein Prüflauf startet, **When** er das Projekt einrichtet, **Then** installiert er es mit den Entwicklungswerkzeugen und den genauen Versionen aus der Lock-Datei, so wie die README es für die Entwicklung beschreibt.
3. **Given** das Projekt ist eingerichtet, **When** der Lauf prüft, **Then** führt er denselben Prüfbefehl aus wie lokal (`python -m tools.check`), und alle drei Prüfungen laufen, auch wenn eine davon scheitert.
4. **Given** alle Prüfungen bestehen, **When** der Lauf endet, **Then** ist er grün; **Given** mindestens eine scheitert oder die Installation scheitert, **Then** ist er rot, und das Protokoll zeigt die Zusammenfassung „Ergebnis“ von `tools.check` bzw. die Fehlermeldung der Installation.
5. **Given** die Tests der Oberfläche brauchen Qt, **When** sie im Lauf ohne Bildschirm ausgeführt werden, **Then** laufen sie dort ebenso wie lokal (kein Abbruch wegen fehlender Anzeige).

---

### User Story 2 - Prüflauf von Hand starten (Priority: P2)

Als Entwickler möchte ich einen Prüflauf für den aktuellen `master` auch ohne neuen Push auf der Projektseite starten können, z. B. um zu sehen, ob ein Stand nach einer Änderung bei GitHub (neues Abbild des Prüfsystems) noch besteht, oder um einen gescheiterten Lauf zu wiederholen.

**Why this priority**: Nützlich, aber nicht nötig für den Kern; ohne diese Möglichkeit müsste man einen leeren Stand senden, um erneut zu prüfen.

**Independent Test**: Auf der Projektseite unter „Actions“ den Workflow von Hand starten; es entsteht ein Lauf für den aktuellen `master`, der wie in US1 abläuft.

**Acceptance Scenarios**:

1. **Given** der Workflow ist auf `master` vorhanden, **When** der Entwickler ihn auf der Projektseite von Hand startet, **Then** läuft die Prüfung wie in US1 für den aktuellen `master`.

---

### User Story 3 - Dokumentation und offene Punkte passen zum neuen Stand (Priority: P3)

Als Entwickler und als Besucher der Projektseite möchte ich in der README und in der Anleitung zum Veröffentlichen lesen, dass und wann auf GitHub geprüft wird und wo ich das Ergebnis sehe. Die Liste offener Punkte soll festhalten, was erledigt ist (Linux, Python 3.14) und was bewusst offen bleibt (Windows, macOS, weitere Python-Versionen).

**Why this priority**: Ergänzt das Feature; ohne sie läuft die Prüfung trotzdem.

**Independent Test**: README (englisch und deutsch), `docs/VEROEFFENTLICHEN.md` und `docs/OFFENE_PUNKTE.md` lesen; alle nennen den Prüflauf übereinstimmend.

**Acceptance Scenarios**:

1. **Given** die README (beide Sprachen), **When** ein Leser den Abschnitt zur Entwicklung liest, **Then** erfährt er, dass GitHub nach jedem Push auf `master` die Prüfungen unter Linux ausführt.
2. **Given** `docs/VEROEFFENTLICHEN.md`, **When** der Entwickler einen Stand gesendet hat, **Then** sagt ihm die Anleitung, wo er das Ergebnis des Prüflaufs ansieht und was bei einem roten Lauf zu tun ist.
3. **Given** `docs/OFFENE_PUNKTE.md`, **When** das Feature fertig ist, **Then** ist der CI-Punkt abgehakt, ein neuer Punkt für Windows und macOS ist eingetragen (mit den bekannten Hindernissen in den Tests), und der Punkt zur Lock-Datei vermerkt, dass Linux mit Python 3.14 geprüft ist.

---

### Edge Cases

- Mehrere Pushs auf `master` kurz hintereinander: Ein noch laufender Lauf für einen älteren Stand wird abgebrochen, geprüft wird der neueste.
- Die Lock-Datei lässt sich auf dem Prüfsystem nicht installieren (z. B. ein Paket hat für Python 3.14 unter Linux keine passende Version): Der Lauf endet rot in der Installation, das Protokoll nennt das Paket.
- Ein Test ist nur lokal grün, weil er Dateien oder Einstellungen außerhalb des Repos nutzt (z. B. `~/.config/cmd-partitionscout/`, VICE): Der Lauf wird rot; das deckt eine versteckte Abhängigkeit auf und ist gewollt.
- Tests, die nur mit `CMD_PS_SLOW=1` laufen, und Tests, die unter root übersprungen werden, verhalten sich im Lauf wie lokal (übersprungen bzw. ausgeführt, je nach Umgebung).
- Mutationstests (`python -m tools.mutation`, rund 10 Minuten) laufen im Prüflauf nicht; sie bleiben ein lokaler Schritt.
- Der Workflow wird auf einem anderen Branch als `master` gepusht: Das kommt nicht vor, weil nur `master` gesendet wird (Pre-Push-Schutz aus Spec 034); ein Lauf entsteht dann nur durch den Start von Hand.
- Die Prüfung auf private Daten beim Senden (Spec 033/034) prüft auch die neue Workflow-Datei; sie darf keine Funde auslösen.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Das Repo MUST einen Workflow für GitHub Actions enthalten, der bei jedem Push auf `master` automatisch startet und sich zusätzlich auf der Projektseite von Hand starten lässt. Andere Auslöser (Pull Requests, Zeitplan, andere Branches, Tags) MUST NOT vorhanden sein.
- **FR-002**: Der Lauf MUST unter Linux mit Python 3.14 stattfinden, in genau einer Konfiguration.
- **FR-003**: Der Lauf MUST das Projekt aus dem geprüften Commit mit den Entwicklungswerkzeugen installieren und dabei die Lock-Datei `requirements-lock.txt` als Vorgabe der Versionen nutzen; die Befehle MUST denen der README für die Entwicklung entsprechen.
- **FR-004**: Der Lauf MUST die Prüfungen mit `python -m tools.check` ausführen, ohne zusätzliche Argumente und ohne die Prüfungen im Workflow nachzubauen. Der Lauf ist genau dann erfolgreich, wenn Installation und `tools.check` erfolgreich sind.
- **FR-005**: Der Lauf MUST Qt ohne Bildschirm betreiben, sodass alle Tests der Oberfläche laufen; dafür nötige Systembibliotheken MUST der Workflow selbst einrichten.
- **FR-006**: Der Workflow MUST nur Leserechte auf das Repo haben und MUST NOT Geheimnisse (Secrets) nutzen oder etwas ins Repo schreiben.
- **FR-007**: Laufen für denselben Branch mehrere Läufe gleichzeitig, MUST der ältere zugunsten des neueren abgebrochen werden.
- **FR-008**: Ein automatischer Test im Projekt MUST sicherstellen, dass der Workflow mit der Lock-Datei installiert und `python -m tools.check` aufruft, damit Workflow und README nicht auseinanderlaufen.
- **FR-009**: `README.md` und `README.de.md` MUST gemeinsam um einen Hinweis auf den Prüflauf ergänzt werden; `docs/VEROEFFENTLICHEN.md` MUST beschreiben, wo das Ergebnis nach dem Senden zu sehen ist und was bei einem roten Lauf zu tun ist.
- **FR-010**: `docs/OFFENE_PUNKTE.md` MUST nach US3 Szenario 3 angepasst werden.
- **FR-011**: Der neue Stand MUST die Prüfung auf private Daten (`python -m tools.publish check`) ohne Funde bestehen.

### Key Entities

- **Workflow**: Beschreibung des Prüflaufs im Repo (Auslöser, System, Python-Version, Schritte).
- **Prüflauf**: eine Ausführung des Workflows für genau einen Commit von `master`; Ergebnis grün oder rot, mit Protokoll.
- **Lock-Datei, `tools.check`**: bestehend, unverändert wiederverwendet.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Nach dem Senden des Features erscheint für den neuen `master`-Commit genau ein Prüflauf, und er endet grün.
- **SC-002**: Ein Prüflauf dauert vom Start bis zum Ergebnis höchstens 10 Minuten (lokal brauchen die Prüfungen rund 70 s).
- **SC-003**: Im Prüflauf laufen dieselben Tests wie lokal; die Zahl der bestandenen Tests weicht von der lokalen Zahl nur um Tests ab, die von der Umgebung abhängig übersprungen werden (root, `CMD_PS_SLOW`).
- **SC-004**: Ein von Hand gestarteter Lauf entsteht mit höchstens drei Klicks auf der Projektseite.
- **SC-005**: Ein Leser der README findet in höchstens einem Absatz, dass und wann auf GitHub geprüft wird.

## Assumptions

- Entscheidungen des Entwicklers vom 21.12.2026: nur Python 3.14, nur Linux, Auslöser Push auf `master` und Start von Hand. Windows, macOS, Python 3.10 bis 3.13 und ein Zeitplan sind ausdrücklich außerhalb des Umfangs; Windows und macOS kommen als eigener offener Punkt, weil die Tests dort heute nicht laufen (z. B. `fcntl` und `os.geteuid()` in Tests).
- `tools.check` und die Lock-Datei bleiben unverändert; muss die Lock-Datei für Linux ergänzt werden (z. B. weil ein Paket fehlt), ist das ein kleiner Fix innerhalb des Features.
- Das Repo ist öffentlich; GitHub Actions ist für öffentliche Repos kostenlos und standardmäßig eingeschaltet.
- Der Release-Workflow (Pakete für Windows, macOS, Linux) ist ein eigener offener Punkt und nicht Teil dieses Features.
- Das Ergebnis eines Laufs wird nur angezeigt, es blockiert nichts: `master` ist zu dem Zeitpunkt schon gesendet. Ein roter Lauf wird mit dem nächsten gesendeten Stand behoben.
- Analyse-Log nicht betroffen: Die Anwendung und die Auswertung ändern sich nicht.
