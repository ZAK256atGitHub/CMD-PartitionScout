# Feature Specification: App-Symbol

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-22

**Status**: Implemented

**Input**: User description: "App-Symbol für CMD PartitionScout (Teil „App-Symbol“ des offenen Punkts „Wiedererkennung“). Motiv: Entwurf A „Scheibe im Licht“, vom Entwickler am 22.12.2026 gewählt, von Claude ohne Copilot-Vorlage als SVG gezeichnet: hellblaue Plattenscheibe (#706DEB) füllt das Quadrat, kleine hellblaue Lampe oben links wirft einen gelben Lichtsektor (#EDF171) als Partition auf die Scheibe, dunkelblaue Nabe (#2E2C9B); nur Colodore-Farben. Umfang: SVG ins Paket, PNGs 16/22/24/32/48/64/128/256/512 per Skript aus der SVG (nicht von Hand), Fenstersymbol der Anwendung (alle Größen), Desktop-Name setzen, damit das Symbol unter Wayland erscheint; prüfen, ob das Logo ins „Über“-Fenster kommt; Herkunftsvermerk („mit Claude erstellt“) in README.md/README.de.md (gemeinsam) und LICENSE; OFFENE_PUNKTE fortschreiben. Nicht im Umfang: .desktop-Datei/Installation, .ico/.icns für Windows/macOS, Banner, Release (kommen mit dem Release-Feature). Analyse-Log nicht betroffen. Feature Branch: nicht erstellt, Arbeit auf develop. Ordner specs/036-app-symbol."

## Clarifications

### Session 2026-12-22

- Q: Soll das Symbol auch im „Über“-Fenster erscheinen? → A: Ja, im Reiter „Über“ links neben dem Programmnamen, etwa 64 px (US2, FR-006)
- Q: Welches Motiv? (Nach Ansicht von Entwurf A in der laufenden App: „gefällt mir nicht“) → A: Neuer Entwurf E2 im Stil des Icon-Sets V2, von Claude ohne V2 als Vorlage gezeichnet: dunkelblaue Platte mit grauem Rand und Spuren, Taschenlampe oben links beleuchtet Partitionen (gelb, eine braun), Karomuster im Lichtkegel. Ersetzt Entwurf A (FR-001).
- Q: Wie sieht das Symbol bei 16–24 px aus? (E2 verkleinert wird zu „nur einem Kreis“) → A: Eigene, Pixel für Pixel gesetzte Klein-Fassung je Größe 16, 22, 24 px: runde Scheibe mit hellem Rand und Ringnabe, Lampe mit Trichterkopf und weißer Linse, gerader Lichtstrahl in den gelben Sektor mit brauner Partitionsgrenze (FR-001, FR-002).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Die Anwendung ist an ihrem Symbol erkennbar (Priority: P1)

Als Anwender starte ich CMD PartitionScout und sehe das eigene Symbol (Taschenlampe beleuchtet eine Platte) in der Titelleiste, in der Taskleiste bzw. im Fensterwechsler statt des allgemeinen Qt-Symbols. So finde ich das Fenster zwischen anderen Programmen schnell wieder.

**Why this priority**: Kern des Features; Voraussetzung für spätere Pakete (Linux-Release), die ein Symbol brauchen.

**Independent Test**: Anwendung starten; das Fenster meldet das neue Symbol in allen Größen; unter X11 (XFCE) erscheint es in Titelleiste und Taskleiste.

**Acceptance Scenarios**:

1. **Given** die Anwendung startet, **When** das Hauptfenster erscheint, **Then** trägt es das neue Symbol, und zwar in den Größen 16, 22, 24, 32, 48, 64, 128, 256 und 512 px.
2. **Given** ein Dialog der Anwendung (z. B. „Über“, Datei öffnen), **When** er erscheint, **Then** trägt er dasselbe Symbol.
3. **Given** eine Wayland-Sitzung, **When** die Anwendung läuft, **Then** meldet sie einen festen Desktop-Namen, über den ein später installierter Desktop-Eintrag das Symbol zuordnet.
4. **Given** das Symbol wird bei 16 px auf hellem und auf dunklem Grund gezeigt, **When** man es betrachtet, **Then** sind Lampe, Lichtstrahl, Scheibe mit gelbem Sektor und Nabe zu unterscheiden (Klein-Fassung).

---

### User Story 2 - Symbol im „Über“-Fenster (Priority: P2)

Als Anwender sehe ich im Reiter „Über“ das Symbol links neben dem Programmnamen.

**Why this priority**: Rundet die Wiedererkennung ab, ist aber für die Bedienung nicht nötig.

**Independent Test**: „Hilfe“ → „Über CMD PartitionScout“ öffnen; links neben dem Namen steht das Symbol in etwa 64 px; die übrigen Angaben und die Funktion „Kopieren“ sind unverändert.

**Acceptance Scenarios**:

1. **Given** das „Über“-Fenster ist offen, **When** der Reiter „Über“ gewählt ist, **Then** steht das Symbol (etwa 64 px, scharf, nicht verzerrt) links neben dem Programmnamen.
2. **Given** der Anwender klickt „Kopieren“, **When** er den Text einfügt, **Then** ist er unverändert gegenüber vorher (das Symbol gehört nicht zum kopierten Text).

---

### User Story 3 - Symbol-Dateien sind reproduzierbar und belegt (Priority: P2)

Als Entwickler habe ich das Symbol als Vektordateien im Projekt (eine große, je eine Pixel-Fassung für 16, 22 und 24 px); alle Rastergrößen entstehen mit einem Befehl daraus. Ein Test stellt fest, wenn eine Rastergröße fehlt oder nicht mehr zu ihrer Vektordatei passt. README und LICENSE nennen, wie das Symbol entstanden ist.

**Why this priority**: Ohne Erzeugung per Befehl laufen Vektor- und Rasterdateien bei jeder Änderung auseinander; der Herkunftsvermerk ist wegen der KI-Entstehung wichtig (Entscheidung vom 22.12.2026).

**Independent Test**: Befehl zum Erzeugen ausführen; danach gibt es genau die neun Rastergrößen; der Test ist grün. Eine Rasterdatei löschen oder die Vektordatei ändern ohne neu zu erzeugen → Test rot.

**Acceptance Scenarios**:

1. **Given** die Vektordateien, **When** der Entwickler den Befehl zum Erzeugen ausführt, **Then** entstehen PNG-Dateien in genau 16, 22, 24, 32, 48, 64, 128, 256 und 512 px, quadratisch, mit Transparenz.
2. **Given** eine Rastergröße fehlt oder hat falsche Maße, **When** die Prüfungen laufen, **Then** schlägt ein Test fehl und nennt die Datei.
3. **Given** eine Vektordatei wurde geändert, die Rasterdateien aber nicht neu erzeugt, **When** die Prüfungen laufen, **Then** schlägt ein Test fehl und nennt den Befehl zum Neuerzeugen.
4. **Given** README (beide Sprachen) und LICENSE, **When** ein Leser sie liest, **Then** erfährt er, dass das App-Symbol mit Claude (KI) erstellt wurde und unter welcher Lizenz es steht.
5. **Given** die installierte Anwendung (nicht aus dem Quellordner), **When** sie startet, **Then** findet sie Symbol-Dateien im installierten Paket.

---

### Edge Cases

- Die Symbol-Dateien fehlen im installierten Paket (z. B. fehlerhafte Installation): Die Anwendung startet trotzdem, mit dem Qt-Standardsymbol, ohne Fehlermeldung an den Anwender.
- Desktop ohne Fenstersymbole (manche Wayland-Desktops ignorieren das Fenstersymbol und brauchen einen Desktop-Eintrag): Das Symbol erscheint dort erst mit dem Desktop-Eintrag aus dem Release-Feature; dieses Feature setzt nur den Desktop-Namen.
- Hohe Bildschirmauflösung (Skalierung 200 %): Im „Über“-Fenster wird eine passende größere Rastergröße verwendet, das Symbol bleibt scharf.
- Darstellung unterschiedlich je Qt-Version beim Erzeugen: Der Vergleich in US3 Szenario 3 muss bei der großen Vektordatei kleine Rundungsunterschiede beim Rastern tolerieren, damit er nicht schon durch eine neue Qt-Version rot wird. Die Pixel-Fassungen haben keine geglätteten Kanten und müssen Pixel für Pixel übereinstimmen.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Das Projekt MUST das Symbol (Entwurf E2) als große Vektordatei und je eine Pixel-Fassung für 16, 22 und 24 px enthalten. Alle verwenden nur die Colodore-Farben Blau `#2E2C9B`, Gelb `#EDF171`, Braun `#553800`, Dunkelgrau `#4A4A4A`, Grau `#7B7B7B`, Hellgrau `#B2B2B2` und Weiß `#FFFFFF`.
- **FR-002**: Ein Entwicklerbefehl MUST PNG-Dateien in 16, 22, 24, 32, 48, 64, 128, 256 und 512 px erzeugen, 16–24 px aus der jeweiligen Pixel-Fassung, die übrigen aus der großen Vektordatei (quadratisch, mit Transparenz); die erzeugten Dateien MUST im Projekt eingecheckt sein.
- **FR-003**: Vektordateien und PNG-Dateien MUST zum installierten Paket gehören und zur Laufzeit ohne Quellordner auffindbar sein.
- **FR-004**: Die Anwendung MUST beim Start das Symbol mit allen Größen als Symbol der Anwendung setzen, sodass Hauptfenster und Dialoge es tragen.
- **FR-005**: Die Anwendung MUST einen festen Desktop-Namen melden (`cmd-partitionscout`, gleich dem Programmnamen der Installation), damit ein späterer Desktop-Eintrag das Symbol unter Wayland zuordnet.
- **FR-006**: Der Reiter „Über“ MUST das Symbol in etwa 64 px links neben dem Programmnamen zeigen; Inhalt und Verhalten von „Kopieren“ bleiben unverändert.
- **FR-007**: Fehlen die Symbol-Dateien zur Laufzeit, MUST die Anwendung ohne Symbol normal starten.
- **FR-008**: Ein automatischer Test MUST prüfen, dass alle neun PNG-Größen vorhanden sind, die richtigen Maße haben und dem aktuellen Rastern ihrer Vektordatei entsprechen (große Vektordatei mit Toleranz für Rundungsunterschiede, Pixel-Fassungen exakt).
- **FR-009**: `README.md` und `README.de.md` MUST gemeinsam einen Herkunftsvermerk enthalten (App-Symbol mit Claude erstellt); `LICENSE` MUST das Symbol ausdrücklich nennen (es steht wie das übrige Projekt unter MIT, mit dem Hinweis auf die KI-Entstehung).
- **FR-010**: `docs/OFFENE_PUNKTE.md` MUST beim Punkt „Wiedererkennung“ den Teil „App-Symbol“ als erledigt vermerken (Motiv E2 mit Klein-Fassung, Entscheidung gegen V2 wegen der Copilot-Bedingungen); offen bleiben Banner, Logo/Wortmarke, Vorschaubild, `.desktop`, `.ico`/`.icns`, Dateisymbol für `.dhd`.

### Key Entities

- **Vektordateien des Symbols**: große Fassung (ab 32 px) und Pixel-Fassungen (16, 22, 24 px); einzige Quellen des Motivs.
- **Rastergrößen**: neun PNG-Dateien, aus der passenden Vektordatei erzeugt.
- **Desktop-Name**: fester Bezeichner der Anwendung für den Desktop (`cmd-partitionscout`).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Nach dem Start zeigt das Hauptfenster in 100 % der Starts das neue Symbol (unter X11/XFCE in Titel- und Taskleiste sichtbar).
- **SC-002**: Alle neun Rastergrößen entstehen mit einem einzigen Befehl in höchstens 10 Sekunden.
- **SC-003**: Das Symbol ist bei 16 px auf hellem und dunklem Grund als Lampe, die einen gelben Sektor einer Scheibe beleuchtet, zu erkennen (Sichtprüfung des Entwicklers anhand eines Vorschaubogens).
- **SC-004**: Die Prüfungen erkennen jede fehlende oder veraltete Rastergröße (Gegenprobe: Datei löschen, Farbe der großen Vektordatei ändern bzw. ein Pixel einer Pixel-Fassung ändern → Test rot).
- **SC-005**: Der Text von „Kopieren“ im „Über“-Fenster ist Zeichen für Zeichen derselbe wie vorher.

## Assumptions

- Motiv und Entscheidung: Entwurf E2, am 22.12.2026 vom Entwickler gewählt (ersetzt den zuerst gewählten Entwurf A); von Claude als SVG-Code gezeichnet, im Stil, aber ohne Vorlage aus Icon-Set V2 (Copilot). V2 wird nicht verwendet.
- E2 ist bei 16–24 px nicht erkennbar (Lampe und Licht verschwimmen); deshalb gibt es je Größe eine Pixel-Fassung, Runde 2 der Klein-Fassung, Variante mit Partitionsgrenze (Wahl des Entwicklers vom 22.12.2026).
- Das Rastern geschieht mit der vorhandenen Qt-Bibliothek des Projekts; keine neue Abhängigkeit.
- Der Desktop-Eintrag (`.desktop`), die Installation ins Symbolthema, `.ico`/`.icns`, Banner und das Release kommen mit dem Release-Feature.
- Rechtlich: Anthropic überträgt seine Rechte an Ausgaben an den Nutzer; KI-erzeugte Bilder sind möglicherweise nicht urheberrechtlich geschützt. Das Symbol steht unter MIT wie das Projekt; der Vermerk macht die Entstehung offen (keine Rechtsberatung).
- Analyse-Log nicht betroffen: Die Auswertung ändert sich nicht.
