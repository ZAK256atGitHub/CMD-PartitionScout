# Feature Specification: README-Banner und Vorschaubild

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-22

**Status**: Implemented

**Input**: User description: "README-Banner und GitHub-Vorschaubild für CMD PartitionScout (Teil „Banner“ und „Vorschaubild“ des offenen Punkts „Wiedererkennung“). Entwurf vom Entwickler am 22.12.2026 gewählt: moderner Retro-Look – Karte mit abgerundeten Ecken, dunkler Verlauf zu Colodore-Blau, Rasterzeilen, Lichtschein hinter der Lampe, links das App-Symbol E2, rechts die Wortmarke „CMD PartitionScout“ in einer eigenen 5×7-Pixelschrift mit Verlauf Weiß → Hellblau und Schlagschatten, darunter der Slogan in einer klaren Schrift, darunter ein Balken in den Partitionsfarben der Laufwerksgrafik. Slogan deutsch „Bringt Licht ins Dunkel.“, englisch „Brings light into the dark.“. Je Sprache ein Banner 1280×320 oben in der jeweiligen README; Vorschaubild 1280×640 (englisch) für GitHub, Upload von Hand. Bilder per Entwicklerbefehl erzeugen, unter docs/images/; Test auf Vorhandensein, Maße, Einbindung. Herkunftsvermerk wie beim App-Symbol. OFFENE_PUNKTE fortschreiben. Nicht im Umfang: Änderungen an der App, Upload. Analyse-Log nicht betroffen. Feature Branch: nicht erstellt, Arbeit auf develop. Ordner specs/037-readme-banner."

## Clarifications

### Session 2026-12-22 (vor der Spezifikation, anhand von Entwürfen)

- Q: Welcher Stil? → A: Erst C64-Startbildschirm entworfen, vom Entwickler verworfen („moderner Retro-Look“); gewählt: dunkler Verlauf mit Rasterzeilen, Lichtschein, Pixel-Wortmarke, Partitionsbalken, abgerundete Ecken.
- Q: Welcher Slogan? → A: „Bringt Licht ins Dunkel.“ / „Brings light into the dark.“ Der Slogan enthält weder „CMD“ noch „Partition“, weil beides schon im Namen steht.
- Q: Wie ist der Name gefärbt? → A: Einheitlich, Verlauf Weiß → Hellblau; „CMD“ nicht hervorgehoben.
- Q: Ein Banner oder je Sprache eins? → A: Je Sprache eins.
- Q: Vorschaubild für GitHub im selben Feature? → A: Ja; hochladen macht der Entwickler in den Repo-Einstellungen.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Banner oben in der README (Priority: P1)

Als Besucher der GitHub-Seite sehe ich ganz oben ein Banner mit Symbol, Programmname und Slogan und erkenne sofort, worum es geht und dass es ein Retro-Projekt ist. Wer die deutsche README öffnet, sieht das deutsche Banner.

**Why this priority**: Die Startseite auf GitHub ist der erste Eindruck des Projekts; das Banner ist der sichtbare Kern des Features.

**Independent Test**: `README.md` und `README.de.md` im Markdown-Vorschaumodus bzw. auf GitHub öffnen; ganz oben steht das jeweilige Banner, darunter der bisherige Inhalt.

**Acceptance Scenarios**:

1. **Given** `README.md` (englisch), **When** sie angezeigt wird, **Then** steht ganz oben das englische Banner mit dem Slogan „Brings light into the dark.“ und einem englischen Alternativtext.
2. **Given** `README.de.md`, **When** sie angezeigt wird, **Then** steht ganz oben das deutsche Banner mit „Bringt Licht ins Dunkel.“ und einem deutschen Alternativtext.
3. **Given** die GitHub-Seite im hellen und im dunklen Design, **When** das Banner erscheint, **Then** wirkt es in beiden ohne störende Ränder (die Ecken außerhalb der abgerundeten Karte sind durchsichtig).
4. **Given** die Sprachumschaltung „English | Deutsch“, **When** man das Banner einfügt, **Then** bleibt die Umschaltung erhalten und funktioniert wie bisher.

---

### User Story 2 - Vorschaubild für Links auf das Projekt (Priority: P2)

Als Entwickler habe ich ein Vorschaubild im Format 1280×640, das ich in den GitHub-Einstellungen als „Social preview“ hochlade. Wer einen Link auf das Repo in einem Forum oder Chat teilt, sieht dann Symbol, Name und Slogan statt des allgemeinen GitHub-Bildes.

**Why this priority**: Wichtig für die Verbreitung in der Retro-Gemeinde (Foren), aber erst wirksam, wenn es hochgeladen ist.

**Independent Test**: Die Bilddatei hat 1280×640 Pixel, ist kleiner als 1 MB und zeigt Symbol oben, Name und Slogan darunter.

**Acceptance Scenarios**:

1. **Given** das Vorschaubild, **When** man es öffnet, **Then** hat es genau 1280×640 Pixel, zeigt das Symbol mittig oben und darunter Name und englischen Slogan.
2. **Given** GitHub schneidet Vorschaubilder je nach Plattform zu, **When** das Bild gezeigt wird, **Then** liegen Symbol, Name und Slogan mit Abstand zum Rand, sodass nichts Wichtiges abgeschnitten wird.

---

### User Story 3 - Bilder reproduzierbar und belegt (Priority: P2)

Als Entwickler erzeuge ich alle drei Bilder mit einem Befehl neu, etwa nach einer Änderung am Symbol oder am Slogan. Ein Test stellt fest, wenn ein Bild fehlt, falsche Maße hat oder eine README es nicht mehr einbindet. README und LICENSE nennen die Herkunft.

**Why this priority**: Von Hand bearbeitete Bilder laufen bei Änderungen am Symbol auseinander; der Herkunftsvermerk ist wegen der KI-Entstehung wichtig.

**Independent Test**: Befehl ausführen; danach liegen die drei Bilder unter `docs/images/`; Test grün. Ein Bild löschen oder die Einbindung aus einer README entfernen → Test rot.

**Acceptance Scenarios**:

1. **Given** Symbol, Schrift und Slogans, **When** der Entwickler den Befehl ausführt, **Then** entstehen die zwei Banner (1280×320) und das Vorschaubild (1280×640).
2. **Given** ein Bild fehlt oder hat falsche Maße, **When** die Prüfungen laufen, **Then** schlägt ein Test fehl und nennt die Datei und den Befehl.
3. **Given** eine README bindet ihr Banner nicht ganz oben ein, **When** die Prüfungen laufen, **Then** schlägt ein Test fehl.
4. **Given** README (beide Sprachen) und LICENSE, **When** ein Leser sie liest, **Then** erfährt er, dass Banner und Vorschaubild mit Claude erstellt wurden und unter MIT stehen.

---

### Edge Cases

- Die Schrift des Slogans fehlt auf dem Rechner, auf dem der Befehl läuft: Der Befehl bricht mit einer verständlichen Meldung ab, statt still eine Ersatzschrift zu verwenden.
- Ein Buchstabe des Namens fehlt in der Pixelschrift (z. B. nach einer Namensänderung): Der Befehl bricht mit einer Meldung ab, die den Buchstaben nennt.
- Das Symbol wird geändert: Nach erneutem Ausführen des Befehls zeigen alle Bilder das neue Symbol; der Test prüft nicht Pixel für Pixel, weil Schriftglättung je Rechner abweicht.
- Sehr schmale Anzeige (Handy): Das Banner wird von GitHub verkleinert; der Name bleibt lesbar, weil er groß und in Pixelschrift gesetzt ist.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Das Projekt MUST zwei Banner von 1280×320 Pixeln enthalten, eines mit englischem und eines mit deutschem Slogan, im gewählten Retro-Look (siehe Clarifications): abgerundete Karte mit durchsichtigen Ecken, dunkler Verlauf zu Colodore-Blau `#2E2C9B`, Rasterzeilen, Lichtschein hinter der Lampe, App-Symbol links, Wortmarke „CMD PartitionScout“ rechts, Slogan darunter, Partitionsbalken darunter.
- **FR-002**: Die Wortmarke MUST in einer eigenen Pixelschrift gesetzt sein (von Claude entworfen, nicht der Zeichensatz des C64), einheitlich im Verlauf Weiß → Hellblau `#706DEB` mit Schlagschatten.
- **FR-003**: Die Slogans MUST „Brings light into the dark.“ (englisch) und „Bringt Licht ins Dunkel.“ (deutsch) lauten, in einer klaren, frei lizenzierten Schrift.
- **FR-004**: Der Partitionsbalken MUST die Farben der Partitionstypen aus der Laufwerksgrafik der App verwenden.
- **FR-005**: Das Projekt MUST ein Vorschaubild von 1280×640 Pixeln (englisch, Symbol mittig oben, Name und Slogan darunter, gleicher Look) unter 1 MB enthalten.
- **FR-006**: `README.md` MUST das englische, `README.de.md` das deutsche Banner als erstes Element einbinden, mit Alternativtext in der jeweiligen Sprache; beide README werden gemeinsam geändert.
- **FR-007**: Ein Entwicklerbefehl MUST alle drei Bilder aus App-Symbol, Pixelschrift und Slogans erzeugen; die Bilder MUST unter `docs/images/` eingecheckt sein.
- **FR-008**: Ein automatischer Test MUST prüfen, dass alle drei Bilder vorhanden sind und die richtigen Maße haben, dass das Vorschaubild unter 1 MB bleibt und dass jede README ihr Banner einbindet.
- **FR-009**: Der Befehl MUST abbrechen, wenn die Slogan-Schrift fehlt oder ein Zeichen des Namens nicht in der Pixelschrift vorkommt.
- **FR-010**: `README.md`, `README.de.md` und `LICENSE` MUST den Herkunftsvermerk auf Banner und Vorschaubild ausdehnen (mit Claude erstellt, MIT).
- **FR-011**: `docs/OFFENE_PUNKTE.md` MUST beim Punkt „Wiedererkennung“ Banner und Vorschaubild als erledigt vermerken, dazu den Hinweis, dass das Vorschaubild von Hand hochzuladen ist; offen bleiben `.desktop`, `.ico`/`.icns` und Dateisymbol.

### Key Entities

- **Banner (englisch, deutsch)**: Bild 1280×320, je README eines.
- **Vorschaubild**: Bild 1280×640 für die GitHub-Einstellung „Social preview“.
- **Pixelschrift**: eigene Glyphen 5×7 (mit Unterlängen) für die Zeichen der Wortmarke.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Beide README zeigen auf GitHub ganz oben ihr Banner, im hellen und im dunklen Design ohne sichtbare Ecken außerhalb der Karte.
- **SC-002**: Alle drei Bilder entstehen mit einem einzigen Befehl in höchstens 10 Sekunden.
- **SC-003**: Das Vorschaubild hat genau 1280×640 Pixel und weniger als 1 MB.
- **SC-004**: Die Prüfungen erkennen ein fehlendes Bild, falsche Maße und eine fehlende Einbindung (Gegenprobe: je ein Fall → Test rot).
- **SC-005**: Der Entwickler bestätigt bei der Sichtprüfung, dass die Bilder dem gewählten Entwurf entsprechen.

## Assumptions

- Entwurf und Entscheidungen vom 22.12.2026 (Clarifications); Vorlage sind die Entwurfsbilder im Scratchpad.
- Das App-Symbol E2 aus Spec 036 wird unverändert verwendet.
- Die Slogan-Schrift ist eine frei lizenzierte Schrift, die auf dem Entwicklerrechner installiert ist (Entwurf: Noto Sans, SIL Open Font License); in ein Bild gerendert wird sie nicht weitergegeben, daher keine Lizenzdatei im Projekt nötig.
- Die Bilder werden nicht Pixel für Pixel getestet, weil die Schriftglättung je Rechner abweicht; der Test prüft Vorhandensein, Maße, Größe und Einbindung.
- Das Hochladen des Vorschaubilds geht nicht per git; der Entwickler macht es in den Repo-Einstellungen auf GitHub.
- „Logo im Über-Fenster“ aus dem Punkt „Wiedererkennung“ ist mit dem Symbol aus Spec 036 erledigt; eine Wortmarke im Über-Fenster ist nicht geplant.
- Analyse-Log nicht betroffen: Die App ändert sich nicht.
