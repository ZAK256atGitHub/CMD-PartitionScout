# Research: macOS-Release als DMG (Spec 042)

Stand 23.12.2026. Untersucht wurden die echten Dateien (Wheels von PyPI, Python-Paket der GitHub-Runner, Quelltext von PyInstaller 6.22.3) unter Linux, ohne sie auszuführen.

## R1 Runner

- **Decision**: arm64 auf `macos-15`, x64 auf `macos-15-intel`; Tests und Bau auf denselben Labels.
- **Rationale**: Feste Versionen wie bei Spec 040. macOS 15 ist die älteste angebotene Fassung und damit am nächsten an der Mindestversion.
- **Alternatives**: `macos-26`/`macos-26-intel` – neuer, prüft die Mindestversion schlechter; `macos-latest` wandert.

## R2 Mindestversion

- **Decision**: macOS 14.4 in `LSMinimumSystemVersion`, README und Release-Text.
- **Rationale**: Die Qt-Frameworks in PySide6 6.12.1 tragen `minos 14.4`, obwohl das Wheel `macosx_14_0` heißt. Die Bindungen (`*.abi3.so`, `libpyside6`, `libshiboken6`) tragen sogar `minos 26.0`; dyld lehnt Bibliotheken deshalb nicht ab, und ihre importierten Systemsymbole sind alle alt (kein `__hash_memory`; das jüngste ist `__libcpp_verbose_abort`, vorhanden seit macOS 13.3). Python selbst verlangt nur 10.15.
- **Offen**: Gestartet wird nur auf macOS 15. Auf 14.4 ist es aus den Symbolen abgeleitet, nicht ausprobiert.

## R3 Python der Runner

- `setup-python` installiert für beide Architekturen dasselbe universal2-Paket von python.org (3.14.11) nach `/Library/Frameworks/Python.framework`. Eigene Bibliotheken: `libssl.3`, `libcrypto.3`, `libzstd.1`, `libncurses.6` (nur für `_curses`/`readline`-Umfeld), Tcl/Tk (ausgeschlossen).
- Statisch oder aus dem System: XZ 5.2.3 (in `_lzma`), libmpdec 4.0.1 (in `_decimal`), Expat (in `pyexpat`), SQLite (in `_sqlite3`). zlib, bzip2 und libffi kommen von macOS.
- OpenSSL ist 3.5.10, Zstandard 1.6.0 – dieselben Fassungen wie im Windows-Paket.

## R4 PyInstaller

- **Decision**: gleiche Spec-Datei, Zweig `macos` mit `EXE(target_arch=…)`, `COLLECT`, `BUNDLE`. `target_arch` verkleinert alle universal2-Bibliotheken mit `lipo`.
- PyInstaller signiert ad hoc und warnt bei einem Fehler nur; `PYINSTALLER_STRICT_BUNDLE_CODESIGN_ERROR=1` macht daraus einen Abbruch.
- Aufbau: Code in `Contents/Frameworks`, Daten in `Contents/Resources`, gegenseitig verlinkt. Ordner mit Punkt heißen unter `Frameworks` `…__dot__…`, z. B. `python3__dot__14`.
- Frameworks bekommen zusätzliche `SYMLINK`-Einträge und je eine `Info.plist`. Beim Aussortieren müssen sie mit ihrem Framework bleiben oder gehen, sonst ist die Signatur ungültig.

## R5 Aussortieren

- **Decision**: `pruning.prune` mit eigenem Leser `macho.py` (nur Standardbibliothek). Wurzeln: `*.abi3.so`, `lib-dynload/*.so`, `Python`, Plugins `cocoa`, `offscreen`, `styles`, `iconengines`, `imageformats` ohne `libqpdf` (braucht QtPdf aus einem anderen Paket). Name zum Vergleich ist der letzte Pfadteil (`…/QtCore.framework/Versions/A/QtCore` → `QtCore`).
- **Alternatives**: `macholib` kommt mit PyInstaller nur auf dem Mac; ein eigener Leser ist unter Linux testbar und braucht rund 50 Zeilen.

## R6 DMG

- **Decision**: `hdiutil create -format UDZO -fs HFS+` aus einem Ordner mit App, Link `Applications` → `/Applications` und `README.txt`; bei Fehler bis zu fünf Versuche mit Pause.
- **Rationale**: `hdiutil` gehört zu macOS. „Resource busy“ ist auf GitHub-Runnern ein bekannter, vorübergehender Fehler (CMake-Issue 25671, actions/runner-images 7522).
- **Alternatives**: `create-dmg`, `dmgbuild` – zusätzliche Abhängigkeit nur für Hintergrundbild und Fensterlage.

## R7 Freigabe beim ersten Start

- **Decision**: Anleitung nach Apple (support.apple.com/102445, mh40616): App einmal öffnen, Meldung schließen, „Systemeinstellungen“ → „Datenschutz & Sicherheit“ → „Dennoch öffnen“; der Eintrag bleibt etwa eine Stunde. Kein Terminalbefehl, keine Abschaltung von Gatekeeper. Ctrl-Klick wird nicht genannt, weil er seit macOS 15 nicht mehr genügt.

## R8 Symbol

- **Decision**: `tools/app_icon.py` zeichnet die Mac-Fassung aus Kachel (Verlauf und Lichtschein des Banners) und dem vorhandenen `app-icon.svg`; Fläche 824×824 auf 1024, Eckradius 185,4. Es schreibt `packaging/macos/app-icon.icns` direkt: 16 und 32 px als `ic04`/`ic05` (ARGB, wie `iconutil`), größere als PNG (`ic07`–`ic14`).
- **Rationale**: Die Maße stammen aus Apples Vorlage bis 2025 (Developer Forums 670578). Das Raster von 2025 ist runder; genaue Werte waren nicht zu finden. Ein eigenes `.icon` für macOS 26 braucht Xcode und entfällt.
- **Laufzeit**: `setWindowIcon` ersetzt unter macOS das Dock-Symbol. Im Mac-Paket wird es deshalb nicht gesetzt; das Symbol im „Über“-Fenster bleibt.

## R9 Menü

- **Decision**: „Beenden“ bekommt `QuitRole`. Qt erkennt nur englische Texte von selbst; ohne Rolle stünde es unter „Datei“ und zusätzlich als „Quit“ im Anwendungsmenü. „Über“ und „Über Qt“ haben ihre Rollen seit Spec 032.
- Unter Linux und Windows wirkt die Rolle nicht. Kein Tastenkürzel.

## R10 Bildschirmfotos

- **Decision**: `python -m tools.release bildschirmfotos ORDNER` öffnet `MainWindow` mit Abbildern aus `test_data/real/` und speichert `QWidget.grab()`. Läuft auf jedem System; im Workflow mit der echten Mac-Darstellung (`cocoa`).
- Dazu ein Foto des gestarteten Programms mit `screencapture -x`. Die Runner geben `/bin/bash` das Recht dafür (`configure-tccdb-macos.sh`); der Schritt darf scheitern.
- **Alternatives**: Umgebungsvariable in der App zum Öffnen eines Abbilds – Testcode in der Anwendung.

## R11 Workflow-Eigenheiten

- `timeout` fehlt auf macOS: Zeitgrenze über `timeout-minutes` am Schritt.
- `bash` ist Fassung 3.2; die vorhandene Schleife über die Testdateien läuft damit.
- `veroeffentlichen` lädt nur `release-*`; die Fotos heißen `screenshots-macos-<arch>`.

## R12 Analyse-Log

- **Decision**: nicht betroffen. Auswertung, Reihenfolge in `analyse_disk_set` und Sperre (`flock`, vorhanden unter macOS) ändern sich nicht. Die Snapshots `tests/snapshots/analysis_log-*.json` bleiben gleich und laufen auch unter macOS.

## R13 Lizenzen

- `qt-third-party.txt` enthält schon die Mac-Bestandteile („Cocoa Platform Plugin“, „QEventDispatcher on macOS“). Die Texte `windows-openssl.txt`, `windows-zstd.txt`, `windows-expat.txt` und `windows-mpdecimal.txt` gehören zu Projekten, die im Mac-Paket ebenfalls stecken; vor der Wiederverwendung wird die Fassung verglichen.

## Nachträge aus der Umsetzung

- **T001/T011 (FR-015), 23.12.2026**: Linux-Bau x86_64 vor und nach der Änderung: dieselben 343 Einträge im tar.gz, Größe 43 MiB (AppImage) und 46 MiB (tar.gz). `bestand_pruefen` und Selbsttest von AppImage und tar.gz bestanden.
- **Auswahl der Bibliotheken**: `prune_toc` mit den echten Dateien aus den Mac-Wheels und dem Python von python.org durchgespielt: 138 → 35 Bibliotheken, 313 → 21 Datendateien, Bestandsliste ohne Lücke, rund 64 MiB je Architektur vor dem Packen. Ob PyInstaller auf dem Mac dieselben Dateien sammelt, zeigt erst der Probebau (T022).
- **T012**: Ohne Bildschirm (`offscreen`) schaltet Qt nicht auf das dunkle Farbschema um; die dunklen Fotos sind dort hell, das Werkzeug meldet es. Auf dem Mac ist es ein Fehler.
- **T013**: Zeitgrenzen in `tests/test_mutations.py` und die feste Breite der Legende in `tests/test_partition_bar.py` gelten nur noch unter Linux. `tests/test_file_lock_linux.py` ist an `fcntl` gebunden und läuft damit auch unter macOS.
- **T020**: `python -m tools.check` grün (1866 bestanden, 13 übersprungen), Snapshots unverändert. `python -m tools.publish check` ohne Fund, prüft aber nur den Stand von HEAD; die neuen Dateien prüft `an_GitHub_senden`.
- **T021, erster Prüflauf (51340587746, 23.12.2026)**: Intel-Mac rot nach 19 Minuten, sechs Fehler, alle in den Tests: macOS glättet Schrift über fast alle Grautöne, dadurch fanden vier Farbtests die gesuchte Farbe in einzelnen Pixeln der Beschriftung (jetzt zählt nur, was mindestens 1 % der Fläche deckt); eine Höhe weicht durch Rundung um 1 Pixel ab; `viele_luns` im Generator-Test braucht mehr als 3 Minuten (Linux 25 s), die Grenze für hängende Tests ist jetzt 10 Minuten. Apple Silicon: kein Ergebnis, GitHub hatte 15 Minuten lang keinen Runner frei.
- **T021, zweiter Prüflauf (51350073137, 23.12.2026)**: Linux, Windows und Intel-Mac grün. Apple Silicon (11 Minuten) mit einem Fehler im Test: Das Dateisystem hat eine Kopie von 2 MiB ohne Löcher gespeichert, auf Intel mit; der Inhalt stimmt. Den Platzbedarf kleiner Dateien prüfen die Tests unter macOS nicht mehr, den der großen Abbilder weiterhin. Übersprungen wurden dort nur die Tests für Windows-Sperre, Linux-Menüeintrag, `CMD_PS_SLOW` und die mutmut-Sonde; die `flock`-Tests liefen (SC-005, FR-011).
- **T021, dritter Prüflauf (51355528287, 23.12.2026)**: auf allen vier Systemen grün.
- **T022, Probebau (Lauf 51359975041, 23.12.2026)**: alle acht Pakete gebaut, Bestandsliste ohne Lücke schon beim ersten Bau, Signatur und Selbsttest mit `cocoa` auf beiden Macs bestanden. Artefakte: macOS x64 33,5 MiB, arm64 31,2 MiB (SC-006 erfüllt). Linux und Windows gleich groß wie im Probebau davor (51303471490, Unterschied unter 0,01 %; FR-015). Bauen dauert 1 bis 4,5 Minuten je Paket, die Tests bis 18,5 Minuten.
- **SC-007 hängt von GitHub ab**: Beim ersten Versuch war für Apple Silicon 15 Minuten lang kein Runner frei, der Job wurde abgebrochen. „Re-run failed jobs“ genügte, wartete aber zweimal rund 10 Minuten. Reine Arbeitszeit rund 25 Minuten.
- **T023, erste Durchsicht der Fotos (Probebau 51359975041)**: alle 26 Fotos vollständig, auch die des ganzen Bildschirms (Name in der Menüleiste, Symbol im Dock, Menü „Hilfe“ geht im Anwendungsmenü auf). Zwei Mängel des Mac-Stils von Qt, auf Entscheidung des Entwicklers vor dem Release behoben in `src/cmd_partitionscout/macos_look.py`, nur unter macOS: Gitterlinien der Tabellen blieben im dunklen Modus hell (`#e0e0e0`, jetzt `#505050`); „Info“ im Analyse-Log war eine blasse Sprechblase mit Ausrufezeichen, jetzt ein „i“ auf blauer Scheibe. Der Inhalt des Analyse-Logs ändert sich nicht. Neues Foto `13-analyse-hinweise`, weil die bisherigen keine Hinweise zeigten.
- **T023, zweite Durchsicht (Probebau 51380249309, 23.12.2026)**: Lauf mit allen acht Paketen grün, für das arm64-Paket erst nach Wiederholung wegen fehlender Runner. Alle 28 Fotos in Ordnung: Gitter im dunklen Modus `#505050`, „i“ auf blauer Scheibe, die Symbole für Hinweis (gelbes Dreieck) und Fehler (rot) zeichnet macOS gut erkennbar.
