# Research: App-Symbol

## R1 Rastern der PNGs

- **Decision**: `tools/app_icon.py` rastert je Größe die passende SVG (`source_svg(size)`: Pixel-Fassung `app-icon-<n>.svg`, falls vorhanden, sonst `app-icon.svg`; siehe R8) mit `QSvgRenderer` in ein `QImage` (`Format_ARGB32_Premultiplied`, transparent gefüllt, Antialiasing) je Größe und speichert `app-icon-<n>.png`. Eine Funktion `render(svg_path, size) -> QImage` wird vom Test wiederverwendet. Aufruf `python -m tools.app_icon`, Ausgabe deutsch (welche Dateien geschrieben).
- **Rationale**: `QtSvg` liegt in `PySide6-Essentials` (geprüft am 22.12.2026 im RECORD), also keine neue Abhängigkeit. Dasselbe Verfahren hat die Vorschaubögen der Entwürfe erzeugt.
- **Alternatives considered**: `rsvg-convert`/Inkscape – nicht installiert, neue Systemabhängigkeit; PNGs von Hand – verboten (FR-002).

## R2 Test „PNGs aktuell“

- **Decision**: Test rastert die Quelle jeder Größe neu und vergleicht mit der eingecheckten PNG: gleiche Maße; bei der großen SVG mittlere Abweichung je Kanal < 1,0 und höchstens 2 % der Pixel mit einer Kanalabweichung > 32; bei den Pixel-Fassungen exakt gleich (R8). Meldung nennt Datei und `python -m tools.app_icon`.
- **Rationale**: Exakter Vergleich würde schon bei einer neuen Qt-Version an Kantenpixeln scheitern (Spec, Edge Case); eine geänderte Farbe oder verschobene Form verändert dagegen viele Pixel stark. Gegenprobe im Quickstart.
- **Alternatives considered**: Hash der SVG in einer Begleitdatei – erkennt Änderungen, aber nicht kaputte/abweichende PNGs.

## R3 Laden zur Laufzeit

- **Decision**: `app_icon.app_icon() -> QIcon` fügt jede vorhandene `app-icon-<n>.png` aus `resources.files("cmd_partitionscout") / "icons"` hinzu (`QIcon.addFile` mit `QSize(n, n)`); fehlen alle, ist das Icon leer (`isNull()`), kein Fehler (FR-007). Nur PNGs, damit kein SVG-Bildformat-Plugin zur Laufzeit nötig ist (wichtig für spätere Pakete).
- **Rationale**: Gleiches Muster wie die Lizenztexte (`about_info.license_text`); `as_file`-freier Zugriff genügt, weil das Paket als Ordner installiert wird (editable und normal).

## R4 Symbol und Desktop-Name setzen

- **Decision**: `configure_application(app)` setzt `app.setWindowIcon(app_icon())` (gilt für alle Fenster und Dialoge, FR-004) und `QGuiApplication.setDesktopFileName("cmd-partitionscout")` (FR-005); `app.main()` ruft es direkt nach dem Anlegen der `QApplication` auf.
- **Rationale**: Unter Wayland ordnen Desktops das Symbol über die App-ID zu, die Qt aus dem Desktop-Namen bildet; der Name entspricht dem Programmnamen aus `[project.scripts]` und dem späteren `cmd-partitionscout.desktop`.

## R5 Symbol im „Über“-Fenster

- **Decision**: `QLabel` `icon_label` mit `app_icon().pixmap(QSize(64, 64), devicePixelRatio)` links neben `name_label` in einer `QHBoxLayout` (Abstand 12 px, vertikal zentriert); bei leerem Icon wird das Label ausgeblendet. `copy_details`/`copy_text` bleiben unverändert.
- **Rationale**: FR-006, Klärung vom 22.12.2026; `pixmap` mit Gerätepixelverhältnis wählt bei 200 % die 128er-PNG (Edge Case).

## R6 Herkunftsvermerk und Lizenz

- **Decision**: README beide Sprachen (Abschnitt Lizenz): „Das App-Symbol wurde mit Claude (KI von Anthropic) gestaltet und steht wie das Projekt unter der MIT-Lizenz.“ `LICENSE`: Absatz nach den Ausnahmen, dass das Symbol (`src/cmd_partitionscout/icons/`) unter MIT steht und mit KI erstellt wurde; Icon-Set V2 wird nicht verwendet.
- **Rationale**: FR-009, Entscheidung des Entwicklers vom 22.12.2026 (Copilot-Bedingungen ungeklärt).

## R7 Analyse-Log

- **Decision**: nicht betroffen; keine Änderung an Auswertung, Log oder Snapshots.

## R8 Klein-Fassung für 16–24 px

- **Decision**: Für 16, 22 und 24 px gibt es je eine eigene SVG `app-icon-<n>.svg` mit `viewBox="0 0 n n"` und `shape-rendering="crispEdges"`, die nur aus ganzzahligen Rechtecken besteht (ein Rechteck je Lauf gleichfarbiger Pixel einer Zeile). Inhalt: Pixelkreis als Scheibe mit hellgrauem Rand und Ringnabe, gelber Sektor nach oben links mit brauner Partitionsgrenze, Lampe auf der Diagonale (Körper mit Schalter, Trichterkopf, weiße Linse; jedes Teil mindestens zwei Pixelreihen quer zur Diagonale), gerader Lichtstrahl bis zum Rand. Gerastert ergibt sie genau diese Pixel ohne halbtransparente Kanten; der Test verlangt daher Gleichheit und prüft, dass nur volle oder leere Pixel entstehen.
- **Rationale**: E2 verkleinert verschwimmt bei 16 px zu einem blauen Kreis (Sichtprüfung in der XFCE-Titelleiste, 22.12.2026). Übliches Vorgehen bei Symbolthemen: eigene Zeichnung für kleine Größen. Als SVG bleibt die Quelle Text und läuft durch dasselbe Werkzeug; ein toleranter Vergleich würde bei 16 px ein geändertes Pixel (0,4 % der Fläche) nicht bemerken.
- **Alternatives considered**: Klein-Fassung als eingecheckte PNG ohne SVG – kein einheitlicher Weg über `python -m tools.app_icon`; Klein-Fassung aus Formeln berechnen – erste Runde, Kanten gezackt und Kegel zu breit, vom Entwickler verworfen.
