# Feature Specification: „Über“-Fenster

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-18

**Status**: Implemented

**Input**: User description: "„Über“-Fenster für CMD PartitionScout: Ein neuer Menüeintrag (z. B. Menü „Hilfe“ → „Über CMD PartitionScout“) öffnet ein Fenster mit Name und Version der Anwendung, einer kurzen Beschreibung (zeigt den Inhalt von CMD-HD-Abbildern, nur lesen), Copyright „ZAK256“ und MIT-Lizenz sowie den Lizenzhinweisen für mitgelieferte Fremdsoftware, vor allem PySide6/Qt (LGPL), damit spätere Release-Pakete für Windows, macOS und Linux die nötigen Hinweise mitliefern. Die Oberfläche bleibt deutsch. Das Fenster ändert nichts an der geöffneten Datei. Ob das Analyse-Log betroffen ist, ausdrücklich prüfen (vermutlich nicht, das Fenster hat mit der Auswertung nichts zu tun)."

## Clarifications

### Session 2026-12-18

- Q: Wie soll das „Über“-Fenster aufgebaut sein? → A: Zwei Reiter: „Über“ mit Name, Version, Beschreibung und Copyright; „Lizenzen“ mit einer Liste der Software und dem Lizenztext des gewählten Eintrags.
- Q: Soll das Fenster technische Angaben für Fehlermeldungen zeigen und kopieren können? → A: Ja: Python-, Qt- und PySide6-Version sowie Betriebssystem im Reiter „Über“, dazu eine Schaltfläche „Kopieren“, die Name, Version und diese Angaben als Text in die Zwischenablage legt.
- Q: Soll das Menü „Hilfe“ zusätzlich den eingebauten Eintrag „Über Qt“ bekommen? → A: Ja, als zweiter Eintrag; er öffnet das fertige, englische Fenster von Qt.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Name, Version und Herkunft der Anwendung sehen (Priority: P1)

Als Benutzer möchte ich über das Menü ein Fenster „Über CMD PartitionScout“ öffnen, das mir zeigt, welche Anwendung und welche Version ich benutze, wofür sie gedacht ist und von wem sie stammt. So kann ich z. B. bei einer Fehlermeldung die Version angeben.

**Why this priority**: Kern des Features; ohne dieses Fenster gibt es in der Anwendung keine Stelle, an der die Version steht.

**Independent Test**: Anwendung starten, „Hilfe → Über CMD PartitionScout“ wählen: Ein Fenster zeigt Name, Version, Kurzbeschreibung, Copyright und Lizenz; es lässt sich wieder schließen. Mit geöffneter Projektdatei wiederholen und prüfen, dass Datei, Ansichten und Analyse-Log unverändert bleiben.

**Acceptance Scenarios**:

1. **Given** die Anwendung läuft, **When** der Benutzer „Hilfe → Über CMD PartitionScout“ wählt, **Then** öffnet sich ein Fenster mit dem Namen „CMD PartitionScout“, der Version der laufenden Anwendung, einer Kurzbeschreibung, dem Copyright „ZAK256“ und dem Hinweis auf die MIT-Lizenz.
2. **Given** das Fenster ist offen, **When** der Benutzer es über eine Schaltfläche oder das Schließen-Symbol schließt, **Then** ist er wieder im Hauptfenster, und alles ist so wie vorher.
3. **Given** das Fenster ist offen, **When** der Benutzer „Kopieren“ wählt, **Then** stehen Name, Version, Python-, Qt- und PySide6-Version und das Betriebssystem als Text in der Zwischenablage und lassen sich z. B. in ein Issue einfügen.
4. **Given** eine geöffnete Projektdatei mit ausgewählter Partition, **When** der Benutzer das Fenster öffnet und wieder schließt, **Then** sind Datei, Sperre, Auswahl, Ansichten und Analyse-Log unverändert.

---

### User Story 2 - Lizenzhinweise der mitgelieferten Fremdsoftware lesen (Priority: P2)

Als Benutzer eines fertigen Programmpakets möchte ich im selben Fenster sehen, welche fremde Software die Anwendung mitbringt und unter welcher Lizenz sie steht, mit dem vollständigen Lizenztext. Das erfüllt zugleich die Pflicht, diese Hinweise mitzuliefern, wenn die Anwendung später als Paket für Windows, macOS und Linux verteilt wird.

**Why this priority**: Für die Quelltext-Veröffentlichung nicht nötig, aber Voraussetzung für die späteren Release-Pakete (offener Punkt „GitHub-Actions-Workflow für Releases“).

**Independent Test**: Fenster öffnen, zum Reiter „Lizenzen“ wechseln: Für die Anwendung selbst steht der MIT-Lizenztext, für Qt for Python (PySide6, Shiboken) und Qt der Hinweis auf die LGPL v3 samt vollständigem Lizenztext und Bezugsquelle, ohne Internetverbindung.

**Acceptance Scenarios**:

1. **Given** das Fenster ist offen, **When** der Benutzer die Lizenzen ansieht, **Then** sind die Anwendung (MIT) und jede mitgelieferte Fremdsoftware mit Name, Version, Lizenz und Bezugsquelle aufgeführt.
2. **Given** keine Internetverbindung, **When** der Benutzer einen Lizenztext ansieht, **Then** ist der vollständige Text im Fenster lesbar.
3. **Given** ein langer Lizenztext, **When** er angezeigt wird, **Then** lässt er sich im Fenster scrollen, ohne dass das Fenster größer als der Bildschirm wird.

---

### Edge Cases

- Die Version lässt sich nicht ermitteln (z. B. Start aus dem Quelltext ohne Installation): Das Fenster zeigt statt der Version einen Hinweis wie „unbekannt“ und öffnet sich trotzdem.
- Das Fenster wird mehrmals hintereinander geöffnet: Es erscheint jeweils ein Fenster; die Anwendung bleibt bedienbar, sobald es geschlossen ist.
- Während das Fenster offen ist, kann im Hauptfenster nichts verändert werden (das Fenster ist modal); dadurch kann sich der Zustand nicht unbemerkt ändern.
- Unter macOS erwartet das System die Einträge „Über …“ und „Über Qt“ im Anwendungsmenü; dort dürfen sie stehen statt im Menü „Hilfe“, solange sie erreichbar sind.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Die Menüleiste MUST ein Menü „Hilfe“ rechts neben „Datei“ erhalten, mit den Einträgen „Über CMD PartitionScout“ und darunter „Über Qt“.
- **FR-001a**: „Über Qt“ MUST das von Qt mitgelieferte Fenster mit Qt-Version und Lizenzhinweis öffnen. Es ist englisch und die einzige Ausnahme von FR-009; es ändert ebenso wie das „Über“-Fenster nichts am Zustand (FR-007).
- **FR-002**: Der Eintrag MUST ein Fenster mit dem Titel „Über CMD PartitionScout“ öffnen, das den Namen der Anwendung, ihre Version, eine Kurzbeschreibung (die Anwendung zeigt den Inhalt von CMD-HD-Abbildern), das Copyright „Copyright (c) 2026 ZAK256“ und den Hinweis auf die MIT-Lizenz enthält.
- **FR-003**: Die angezeigte Version MUST dieselbe sein, unter der die Anwendung installiert ist; sie wird nicht an einer zweiten Stelle von Hand gepflegt. Ist sie nicht ermittelbar, MUST „unbekannt“ angezeigt werden.
- **FR-003a**: Das Fenster MUST zwei Reiter haben: „Über“ (geöffnet beim Start des Fensters) mit den Angaben aus FR-002 und „Lizenzen“ mit den Angaben aus FR-004. Im Reiter „Lizenzen“ MUST eine Liste der Software stehen; der Lizenztext des gewählten Eintrags MUST daneben bzw. darunter erscheinen, beim Öffnen ist der erste Eintrag (die Anwendung selbst) gewählt.
- **FR-003b**: Der Reiter „Über“ MUST zusätzlich die technischen Angaben für Fehlermeldungen zeigen: Version von Python, Qt und PySide6 sowie Name und Version des Betriebssystems. Eine Schaltfläche „Kopieren“ MUST Name und Version der Anwendung und diese Angaben als einfachen Text in die Zwischenablage legen: in der ersten Zeile Name und Version der Anwendung, danach eine Angabe je Zeile.
- **FR-004**: Das Fenster MUST die Lizenzen auflisten: die eigene (MIT, vollständiger Text wie in `LICENSE`) und jede Fremdsoftware, die mit der Anwendung ausgeliefert wird, mindestens Qt for Python (PySide6 und Shiboken) und Qt, jeweils mit Name, Version, Lizenz, Bezugsquelle (Web-Adresse) und vollständigem Lizenztext. Zur LGPL v3 MUST auch der Text der GPL v3 enthalten sein, auf die sie aufbaut.
- **FR-005**: Alle Lizenztexte MUST mit der Anwendung ausgeliefert werden und ohne Internetverbindung lesbar sein.
- **FR-006**: Das Fenster MUST modal sein und sich über eine Schaltfläche „Schließen“, die Escape-Taste und das Schließen-Symbol schließen lassen.
- **FR-007**: Öffnen und Schließen des Fensters MUST nichts an der geöffneten Projektdatei, ihrer Sperre, der Auswahl, den Ansichten oder dem Analyse-Log ändern.
- **FR-008**: Das Analyse-Log (Spec 017) MUST unverändert bleiben: Das Fenster ist kein Schritt der Auswertung einer Datei und erzeugt keinen Log-Eintrag; es gibt keine neuen Fachbegriffe für das Glossar.
- **FR-009**: Alle Texte des Fensters außer den Lizenztexten selbst (die im Original, meist englisch, bleiben) MUST deutsch sein.
- **FR-010**: Die beiden Einträge MUST vorerst kein Tastenkürzel erhalten (Tastenkürzel sind ein eigenes, späteres Feature); die Einträge des Menüs „Datei“ MUST unverändert bleiben.
- **FR-011**: Web-Adressen im Fenster MUST sich im Standardbrowser öffnen lassen; ohne Browser oder Netz darf das Fenster dadurch nicht hängen oder abstürzen.

### Key Entities

- **Lizenzhinweis**: eine ausgelieferte Software oder ein mitgelieferter Lizenztext (GPL v3 als Grundlage der LGPL v3) mit Name, Version, Lizenzbezeichnung, Bezugsquelle und vollständigem Lizenztext. Die Anwendung selbst ist der erste Eintrag.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Das Fenster ist von jedem Zustand des Hauptfensters aus mit höchstens zwei Klicks erreichbar und öffnet sich in unter 1 Sekunde.
- **SC-002**: Die im Fenster angezeigte Version stimmt in 100 % der Fälle mit der installierten Version überein.
- **SC-003**: Für 100 % der mitgelieferten Fremdsoftware steht ein Eintrag mit vollständigem Lizenztext im Fenster, ohne Netzverbindung lesbar.
- **SC-004**: Nach dem Schließen des Fensters sind Projektdatei, Sperre, Auswahl, Ansichten und Analyse-Log in 100 % der Fälle unverändert.

## Assumptions

- Die Anwendung wird heute aus dem Quelltext installiert; die einzige Fremdsoftware zur Laufzeit ist Qt for Python (PySide6, Shiboken) samt Qt. Python selbst wird erst mit den Release-Paketen mitgeliefert; dann kommt sein Lizenzhinweis dazu (siehe Out of Scope).
- Qt for Python und Qt werden unter der LGPL v3 genutzt (nicht unter einer kommerziellen Qt-Lizenz).
- Das Copyright lautet wie in `LICENSE`: „Copyright (c) 2026 ZAK256“.
- Die Kurzbeschreibung entspricht der Beschreibung der README. Sie sagt bewusst nicht, dass die Anwendung nur liest, damit ein späteres Feature, das Abbilder ändert, den Text nicht widerlegt (geändert am 18.12.2026).
- Die Anwendung hat nur ein Hauptfenster; ein zweites, gleichzeitig offenes „Über“-Fenster ist nicht nötig.

## Out of Scope

- Lizenzhinweise für Python, für die Drittbestandteile von Qt (z. B. zlib, libpng, FreeType, HarfBuzz) und für weitere Bibliotheken, die erst die Release-Pakete mitbringen (eigener Schritt beim Einrichten des Release-Workflows)
- Prüfen auf neue Versionen, Links zu Spenden oder Webseiten außer den Bezugsquellen
- Tastenkürzel für den Menüeintrag
- Weitere Einträge im Menü „Hilfe“ außer „Über CMD PartitionScout“ und „Über Qt“ (z. B. Handbuch, Glossar)
