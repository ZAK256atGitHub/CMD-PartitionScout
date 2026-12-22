# Research: Windows-Release als portables ZIP für x64 und ARM64

Stand der Fakten: 22.12.2026.

## R1 – Runner, Python, Werkzeuge

- **Decision**: x64 auf `windows-2025`, ARM64 auf `windows-11-arm`, beide mit Python 3.14 und ausdrücklich gesetzter `architecture` (`x64` bzw. `arm64`). PyInstaller 6.22.3 und `requirements-build.txt` bleiben.
- **Rationale**: Beide Runner stehen in der Liste von `actions/runner-images`; Python 3.14.11 gibt es im Manifest von `actions/python-versions` für win32 x64 und arm64; PyInstaller 6.22.3 und PySide6_Essentials/shiboken6 6.12.1 liegen auf PyPI als `win_amd64` und `win_arm64`. Eine feste Runner-Version statt `windows-latest` verhindert stille Wechsel.
- **Alternatives considered**: ARM64 auf x64 bauen – PyInstaller kann keine Fremdarchitektur.

## R2 – Mindestversion von Windows

- **Decision**: x64: Windows 10 Version 1809 oder neuer; ARM64: Windows 11.
- **Rationale**: Die Qt-Dokumentation nennt für x86_64 „Windows 10 (1809 or later)“ und Windows 11, für ARM64 nur „Windows on ARM“ ohne Version; geprüft wird auf Windows 11. Qt 6.12 ist laut Qt die letzte Fassung mit Windows 10: Ein späterer Wechsel auf Qt 6.13 hebt die Mindestversion, das kommt als Hinweis in `docs/OFFENE_PUNKTE.md`.

## R3 – Dateisperre: Fehler im heutigen Code

- **Befund**: `WindowsFileLock` sperrt mit `msvcrt.locking` Byte 0. Laut Microsoft (LockFileEx) kann danach auch derselbe Prozess den Bereich über ein zweites Handle nicht lesen. Die Auswertung öffnet die Dateien aber immer neu (`dev_block.py`, `partition_table.py`, `disk_set.py`, `dhd_analysis.py`). Unter Windows wäre deshalb zu erwarten, dass das Lesen von Block 0 scheitert. Die Nachbildung in den Tests zeigt das nicht.
- **Decision**: Neue Umsetzung mit der Windows-API (`ctypes`, `kernel32`):
  1. `CreateFileW` mit `GENERIC_READ` und nur `FILE_SHARE_READ`. Solange das Handle offen ist, kann kein anderes Programm die Datei zum Schreiben öffnen oder löschen; Lesen bleibt für alle möglich.
  2. `LockFileEx` exklusiv, ohne Warten, auf ein Byte weit hinter dem Dateiende (Offset 2^62). Das erkennt eine zweite Instanz der Anwendung, ohne je einen Lesezugriff zu berühren. Ein Bereich hinter dem Dateiende ist laut Microsoft erlaubt.
  - Fehlerzuordnung: `ERROR_SHARING_VIOLATION` (32), `ERROR_LOCK_VIOLATION` (33), `ERROR_IO_PENDING` (997) → `ALREADY_LOCKED`; `ERROR_FILE_NOT_FOUND` (2), `ERROR_PATH_NOT_FOUND` (3) → `NOT_FOUND`; alles andere → `ACCESS_DENIED`.
- **Rationale**: Spec 003 FR-003 und Spec 012 US „Sperren“ verlangen Schutz davor, dass ein anderer Prozess (z. B. VICE) gleichzeitig schreibt. Schritt 1 leistet das unter Windows wirklich; unter Linux ist `flock` nur eine Absprache.
- **Folge**: Hat ein anderes Programm das Abbild zum Schreiben offen (voraussichtlich VICE mit angehängtem Abbild), meldet die Anwendung unter Windows „bereits gesperrt“. Unter Linux lässt es sich dann trotzdem öffnen. Das entspricht der Spec und kommt in die README.
- **Alternatives considered**: nur ein Byte hinter dem Dateiende mit `msvcrt.locking` – schützt nicht vor Schreibern, und ob die Laufzeit Offsets über 2 GiB annimmt, ist nicht belegt; Dateien über das gesperrte Handle lesen – großer Umbau der Auswertung; `share=0` – sperrt auch die eigenen Lesezugriffe aus.
- **Testbarkeit**: Der Backend bekommt die drei API-Aufrufe als kleines Objekt übergeben. Auf Linux laufen die Entscheidungen mit einer Nachbildung, auf Windows zusätzlich echte Tests (US3 Szenario 3), der zweite Zugriff aus einem eigenen Prozess.

## R4 – Tests unter Windows

- **Decision**:
  - Neues Hilfsmodul `tests/lock_helpers.py` mit `locked_by_other(path)` (Kontext, hält eine Sperre), `is_locked(path)` und `NOT_ROOT_OR_WINDOWS`-Markierung. Es nutzt je System das echte Backend. `fcntl` verschwindet aus `test_main_window.py` und `test_project_file.py`; die reinen Linux-Tests in `test_file_lock.py` importieren es mit `pytest.importorskip` in einem eigenen Modul `test_file_lock_linux.py`.
  - Tests, die Leserechte mit `chmod(0o000)` entziehen, werden unter Windows mit Grund übersprungen (`chmod` setzt dort nur den Schreibschutz).
  - Neue Datei `.gitattributes` mit `* -text`: Git wandelt beim Auschecken unter Windows keine Zeilenenden. Snapshots, Lizenztexte und Prüfsummen bleiben byte-gleich.
  - Der Windows-Job setzt `PYTHONIOENCODING=utf-8` für die Ausgabe, aber **nicht** `PYTHONUTF8`: Fehlende Encoding-Angaben im Code sollen auffallen.
  - `ruff` und `mypy` laufen nur unter Linux; Windows ruft `python -m pytest -q` auf. `mypy` prüft dort andere Zweige (`fcntl` fehlt in den Typen für Windows) und bräuchte sonst doppelte Ausnahmen.
  - `tests/test_install_menu_entry.py` überspringt sich schon selbst; weitere rein lokale Entwicklerwerkzeuge (VICE-Start, Shell-Skripte) bekommen einen Grund.
- **Offen bis zum ersten Lauf**: Wie viele Tests sonst scheitern (Pfade, Schriften, Pixelvergleiche), ist ohne Windows nicht feststellbar. Die Aufgaben sehen dafür Runden mit dem Prüflauf vor.
- **Entwicklungspakete**: Für setproctitle, libcst, librt, ast_serialize und PyYAML der Lock-Datei gibt es Windows-Wheels (cp314 bzw. abi3), mutmut und textual sind reines Python; mutmut 3.10 behandelt Windows ausdrücklich. Keine Marker nötig.

## R5 – PyInstaller-Paket unter Windows

- **Decision**: Dieselbe Spec-Datei mit Zweig je System. Unter Windows: `icon=packaging/windows/app-icon.ico`, `console=False`, nur gebrauchte Qt-Plugins: `platforms/qwindows`, `platforms/qoffscreen`, `styles/*`, `imageformats/*` (ohne `qpdf`), `iconengines/*`. Bibliotheken danach wie unter Linux nur, wenn eine Wurzel sie braucht.
- **Wege und Namen**: Unter Windows liegen Plugins in `PySide6/plugins/`, nicht `PySide6/Qt/plugins/`; TOC-Pfade haben `\`; Dateinamen vergleicht man ohne Groß/klein. Die MSVC-Laufzeit liegt sowohl in `PySide6/` als auch in `shiboken6/`: Ein Name darf dort mehrere Einträge haben, alle bleiben.
- **Abhängigkeiten lesen**: `pefile` (kommt mit PyInstaller unter Windows) liest die Importtabelle; neues Modul `tools/release/pe.py`. `prune` zieht nach `tools/release/pruning.py` um und bekommt eine Funktion zum Normalisieren; das Ergebnis für Linux bleibt gleich (Test).
- **opengl32sw.dll** (20 MB, nur x64, Software-OpenGL): nicht mitliefern. Die Anwendung nutzt Widgets ohne OpenGL; keine Wurzel importiert die Datei.
- **Kein Konsolenfenster**: `sys.stdout` ist dann `None`; siehe R7.
- **Alternatives considered**: `--onefile` – entpackt bei jedem Start, Virenscanner melden es häufiger, Qt wäre nicht austauschbar.

## R6 – Symbol

- **Decision**: `python -m tools.app_icon` schreibt zusätzlich `packaging/windows/app-icon.ico` mit 16, 20, 24, 32, 40, 48, 64 und 256 Pixeln (Liste aus `docs/OFFENE_PUNKTE.md`), jedes Bild als PNG im ICO-Behälter, geschrieben mit `struct`. Die Datei wird eingecheckt; ein Test vergleicht sie wie die PNGs mit einer frischen Darstellung.
- **Rationale**: Qts ICO-Plugin schreibt nur eine Größe; Pillow wäre eine neue Abhängigkeit. PNG im ICO versteht Windows seit Vista.

## R7 – Selbsttest

- **Decision**: `PLATFORM_PLUGINS` und `qt_plugin_dir()` hängen vom System ab (Windows: `{"windows": "qwindows.dll"}`, `PySide6/plugins`). Neue Umgebungsvariable `CMD_PS_SELBSTTEST_BERICHT=<Datei>`: Der Selbsttest schreibt seine Meldungen zusätzlich dorthin (UTF-8), weil ein Programm ohne Konsole keine Ausgabe hat. Der Workflow zeigt die Datei immer an.
- **Start im Workflow**: Schritt mit `shell: bash` (Git Bash gibt es auf den Runnern) und `timeout 60`, wie unter Linux; Qt-Anbindung ist die echte (`QT_QPA_PLATFORM` nicht gesetzt), damit `qwindows.dll` wirklich lädt. Das ZIP wird in einen Ordner mit Leerzeichen und Umlaut entpackt (US1 Szenario 2).
- **Absturz vor dem Selbsttest**: PyInstaller zeigt ohne Konsole einen Dialog; die Zeitgrenze beendet das Programm mit Code 124, der Lauf ist rot.

## R8 – Bestandsliste und Lizenzen

- **Decision**: Jeder Eintrag bekommt ein Feld `systems` (Liste aus `linux`, `windows`). Namen müssen je System eindeutig sein, nicht mehr insgesamt. `bestand_pruefen` und das „Über“-Fenster verwenden nur Einträge des laufenden Systems. Die Spec-Datei packt nur die Lizenztexte des eigenen Systems.
- **Neue Windows-Einträge** (Fundorte im PyInstaller-Ordner bestätigt der erste Probebau): Python (`python3*.dll`, `*.pyd`), OpenSSL (`libcrypto-3*.dll`, `libssl-3*.dll`), libffi (`libffi-8.dll`), Microsoft Visual C++ Runtime (`vcruntime140*.dll`, `msvcp140*.dll`, ggf. `ucrtbase.dll`, `api-ms-win-*.dll`), PyInstaller-Startprogramm (`cmd-partitionscout.exe`) sowie ohne eigene Datei, weil in Python-Module eingebunden: bzip2, XZ Utils, zlib-ng, Zstandard, Expat, mpdecimal. Die Liste folgt `PCbuild/get_externals.bat` von CPython 3.14; aufgenommen wird, was das Paket wirklich enthält.
- **Texte**: aus den Projekten selbst; für die Microsoft-Laufzeit der Abschnitt „Additional Conditions for this Windows binary build“ aus `PC/crtlicense.txt` von CPython, der die Bedingungen der Weitergabe nennt. `qt-third-party.txt` entsteht aus den Qt-Quellen; ob es die Windows-Bestandteile abdeckt, prüft eine Aufgabe.

## R9 – ZIP

- **Decision**: `zipfile` aus der Standardbibliothek, Deflate, sortierte Reihenfolge, ein oberster Ordner, Pfade mit `/`. Inhalt: PyInstaller-Ordner plus `README.txt` aus `packaging/windows/` (UTF-8). Keine `SHA256SUMS` beim Bau (Spec 039 R6).
- **Längster Pfad**: Ein Test begrenzt Pfade im ZIP auf 160 Zeichen; mit üblichem Download-Ordner bleibt das unter 260.

## R10 – Namen und Architektur

- **Decision**: `notes.py` kennt `Target(system, arch, …)` statt nur `Architecture`: `linux/x86_64`, `linux/aarch64`, `windows/x64`, `windows/arm64`. Dateinamen: Linux unverändert, Windows `CMD-PartitionScout-<Version>[-probe]-windows-<arch>.zip`. Die Windows-Architektur kommt aus `sysconfig.get_platform()` (`win-amd64`, `win-arm64`), nicht aus `platform.machine()`: Letzteres kann unter Emulation die Architektur des Rechners statt die von Python nennen.

## R11 – Workflow

- **Decision**: `check.yml` bekommt einen zweiten Job `check_windows` (nur pytest). `release.yml` bekommt `pruefen_windows`; `bauen` braucht `[pruefen, pruefen_windows]`, seine Matrix zwei weitere Einträge. Schritte nur für ein System tragen `if: matrix.system == '…'`. `veroeffentlichen` bleibt, weil es schon alle Artefakte `release-*` einsammelt.
- **Rationale**: Ein roter Windows-Test verhindert so jedes Release (Spec FR-010, FR-013).
- **Alternatives considered**: eigener Workflow für Windows – könnte halbe Releases erzeugen.

## R12 – Texte

- **Decision**: README (beide) mit Abschnitt „Windows“: Auswahl (Einstellungen → System → Info → Systemtyp), zuerst entpacken, Start, Warnung („Der Computer wurde durch Windows geschützt“ → „Weitere Informationen“ → „Trotzdem ausführen“), Prüfsumme mit `certutil -hashfile <Datei> SHA256`, Hinweis zu Dateien, die ein anderes Programm geöffnet hat (R3), austauschbare Qt-DLLs. Release-Text und `README.txt` kurz dasselbe.

## R13 – Analyse-Log

- **Decision**: Keine Änderung. `project_file.py`, `OpenAttempt` und `LockResult` bleiben; R3 ändert nur, wie Windows sperrt. Die Log-Texte („gesperrt, damit kein anderes Programm sie gleichzeitig verändert“) treffen danach auch unter Windows zu. Ein Windows-Test prüft das Log einer geöffneten Datei gegen dieselben Snapshots.

## R14 – Vorgehen ohne eigenen Windows-Rechner

- **Decision**: Alles, was ohne Windows prüfbar ist, wird lokal fertig. Danach braucht es mehrere Runden: senden (`an_GitHub_senden`, je auf Wunsch des Entwicklers), Prüflauf und Probebau ansehen, nachbessern.
- **Folge**: Jede Runde ist ein öffentlicher Commit auf `master`, und der Prüflauf kann dort zeitweise rot sein.
- **Alternative**: Mit einer Windows-VM beim Entwickler ließen sich Tests und Bau vorher lokal ausführen; das spart Runden, ersetzt aber ARM64 nicht.

## Nachträge aus der Umsetzung

### T001 – Vergleichsstand der Linux-Pakete (22.12.2026)

Lokaler Probebau von Commit `5dad7c1` in einer frischen venv: `CMD-PartitionScout-0.1.0-probe-x86_64.AppImage` (45 296 120 Bytes) und `…-probe-x86_64.tar.gz` (48 497 935 Bytes, 342 Einträge). Dateiliste und Namen dienen in T026 als Vergleich; fehlt die Liste, lässt sie sich aus diesem Commit neu bauen.

### T003–T009 – Sperre und Tests

- Die Entscheidungen der Windows-Sperre laufen unter Linux mit einer Nachbildung der vier Aufrufe; die echten Aufrufe prüft erst `check_windows` (`tests/test_file_lock_windows.py`). `mypy --platform win32` meldet im Windows-Teil von `file_lock.py` nichts.
- Leserecht im Windows-Test: `icacls … /deny *S-1-1-0:(RD)` (Gruppe „Jeder“ über ihre feste Kennung, damit der Test nicht von der Systemsprache abhängt).
- Suchlauf unter Linux mit nachgestellten Windows-Regeln (gesperrte Datei weder zum Schreiben zu öffnen noch zu löschen oder umzubenennen): kein Test der Anwendung verstößt dagegen. Ein Lauf mit `-X warn_default_encoding` fand danach nur noch eine fehlende Encoding-Angabe, im reinen Linux-Test `test_install_menu_entry.py`.
- Entpackte echte Abbilder werden unter Windows als Dateien mit Lücken markiert (`tests/real_images.py`), sonst belegt allein `viele_luns` 1,6 GB je Kopie. Ob das greift, zeigt der erste Lauf.

### T011 – Runde 1 (Commit `6673fc2`, 22.12.2026)

- `check` grün. `check_windows` nach 30 Minuten abgebrochen: 576 Tests in einer Minute, dann hing ein Test zwischen `test_mutations.py` und dem Anfang von `test_partition_bar.py`.
- **Alle zehn Tests der echten Windows-Sperre bestanden** (R3 bestätigt).
- Gescheitert, alles Annahmen der Tests: verdoppelte Rückstriche im Markdown-Export (20 Log-Vergleiche), Windows unterscheidet bei Dateinamen nicht zwischen Groß- und Kleinschreibung (2 Tests zu LUN-Dateien), feste Obergrenze der Fensterbreite trotz anderer Schrift (1 Test).
- Für Runde 2: Testdateien laufen einzeln mit Zeitgrenze, nicht ersetzte Dialoge scheitern sofort, das Protokoll erscheint bei Fehlern als öffentliche Anmerkung.

### T011 – Runde 2 (Commit `115331e`, 22.12.2026)

- Lauf in 9½ Minuten vollständig. Die drei Fehlergruppen aus Runde 1 sind behoben. GitHub kürzt Anmerkungen nach rund 4 KB, deshalb sind nur die Ergebnisse bis `test_publish_build.py` lesbar.
- `test_mutations.py`: Der Byte-Durchlauf (3072 Auswertungen) wurde beendet, sehr wahrscheinlich von seiner eigenen Grenze von 60 s; das erklärt vermutlich auch den Hänger in Runde 1. Fünf weitere Tests mit 32-MiB-Abbildern scheiterten, vermutlich an der Grenze von 0,5 s je Auswertung. Beide Grenzen sind unter Windows höher; ob das genügt, zeigt Runde 3.
- `test_partition_bar.py`: Legende 1109 statt höchstens 800 Pixel breit, wegen der Schrift.
- `bestand_pruefen` hielt unter Windows jede Datei für ausführbar (`os.access`). Dort entscheiden jetzt die Endungen `.exe`, `.dll` und `.pyd`.

### T011 – Runde 3 (Commit `301e765`, 22.12.2026)

- `check` grün. Im Protokoll stehen 49 von 50 Testdateien, auch die in Runde 2 nicht lesbaren; die letzte (`test_vice_testdata_units.py`) fehlt, ihr Ergebnis ist offen. Vermutlich endete der Schritt, bevor `tee` alles geschrieben hatte; er wartet jetzt darauf und nennt am Ende die Zahl der Dateien. Alle Korrekturen aus Runde 2 greifen, die zehn Tests der echten Sperre bestehen wieder.
- Ein Fehler: Im Byte-Durchlauf brauchte eine von 3072 Varianten (`$3053B = $00`) einmal 6,73 s statt höchstens 5 s; im Mittel sind es dort rund 0,12 s. Unter Linux ist dieselbe Variante nicht langsamer als das Original, also vermutlich eine Verzögerung des Runners. Eine zu langsame Auswertung wird jetzt einmal wiederholt und scheitert erst, wenn sie wieder zu lange dauert.
- Übersprungene Tests (SC-005), alle mit Grund: `flock` (1 Datei), Menü-Skript für Linux (16), Linux-Pakete (5), Leserecht per `chmod` (2, unter Windows durch den `icacls`-Test ersetzt), nur mit `CMD_PS_SLOW=1` (2, auch unter Linux), Hilfstest nur im Unterprozess (1, auch unter Linux).

### T011 – Runde 4 (Commit `722ff2b`, 22.12.2026)

- Protokoll vollständig: 50 Testdateien, 49 davon ohne Fehler, auch die in Runde 3 fehlende `test_vice_testdata_units.py` (270 Tests).
- Wieder ein Fehler im Byte-Durchlauf, aber bei einer anderen Variante (`$40057 = $FF`, 11,68 s und in der Wiederholung 5,28 s). `test_mutations.py` brauchte zusammen 606 s, der Durchlauf lag damit nahe an seiner Grenze von 600 s. Die Wiederholung aus Runde 3 genügt also nicht.
- Unter Linux rechnet eine Auswertung nur rund 2 ms. Vermutlich wartet sie unter Windows auf die Festplatte: Der Test schreibt vor jeder Auswertung in das Abbild, und die Signatursuche blendet es danach als Speicherbereich ein (`mmap`). Belegt ist das nicht.
- Die Grenze je Auswertung zählt jetzt Rechenzeit statt Uhrzeit, die Wiederholung entfällt. Der Durchlauf darf unter Windows 20 Minuten dauern, der Job 45. Alle 3072 Varianten bleiben.

### T011 – Runde 5 (Commit `be7c6e5`, 22.12.2026)

- `check` und `check_windows` grün; Windows brauchte knapp 19 Minuten. Die Rechenzeit als Grenze genügt, T011 ist damit abgeschlossen.
- Die übersprungenen Tests sind mit den Protokollen der Runden 3 und 4 durchgesehen (Liste bei Runde 3); seitdem kam kein weiterer übersprungener Test dazu.

### T012–T026 – Windows-Paket (22.12.2026)

- **Mit echten Dateien geprüft**: Die Windows-Wheels von PySide6_Essentials, shiboken6 und PyInstaller sowie die Python-Fassungen von nuget.org (alle x64 und ARM64) wurden unter Linux ausgepackt, zu einer Liste wie von PyInstaller zusammengestellt und mit `prune_binaries` und `bestand_pruefen` geprüft. Ergebnis: 57 Bibliotheken (x64) und 54 (ARM64), alle abgedeckt. PyInstaller selbst lief dabei nicht; welche Python-Module es wirklich einpackt, zeigt erst der Probebau (T031).
- **ICU**: Qt nutzt unter Windows die `icuuc.dll` des Systems, das Paket enthält keine eigene.
- **ucrtbase.dll, api-ms-win-*.dll**: werden nicht mitgeliefert (Ergänzung zu R8); sie gehören seit Windows 10 zum System.
- **OpenSSL für ARM64** heißt `libcrypto-3-arm64.dll` und `libssl-3-arm64.dll`.
- **Versionen** der eingebundenen Bibliotheken stammen aus `PCbuild/get_externals.bat` von CPython 3.14.11 und wurden, soweit dort als Text enthalten, in den DLLs bestätigt (nicht für libffi, bzip2 und XZ). Wechselt Python auf eine neuere Fassung, sind sie zu prüfen (`packaging/licenses/inventory.json`).
- **Lücke in den Qt-Lizenzhinweisen**: `qt-third-party.txt` entstand ohne `qtimageformats`; die Hinweise zu LibTIFF und WebP fehlten, obwohl die Plugins mitgeliefert werden, auch in den Linux-Paketen. Die Datei ist neu erzeugt, `qt_hinweise` verlangt jetzt alle vier Module.
- **Architektur der `.exe`**: wird direkt aus dem Dateikopf gelesen, ohne `pefile`, damit es auch unter Linux prüfbar ist.
- **Linux-Vergleich (FR-014)**: Probebau mit derselben Dateiliste wie in T001, Bestandsprüfung und Selbsttest beider Pakete bestanden. Inhaltlich geändert sind nur die Lizenzdateien `inventory.json` und `qt-third-party.txt` und die eigenen Programmteile.

### T027–T030 – Workflow und Release-Text (22.12.2026)

- `pruefen_windows` enthält dieselben Schritte wie `check_windows`; ein Test hält beide gleich. Ein Release dauert dadurch mindestens so lange wie die Windows-Tests (zuletzt knapp 19 Minuten).
- Scheitert Bau oder Starttest, erscheint das Ende des Protokolls oder der Bericht des Selbsttests als öffentliche Anmerkung.
- Neue Lizenzdatei `python-incorporated.txt` für beide Systeme: Aufstellung der in Python eingebundenen Software (u. a. libmpdec, mimalloc) aus der Python-Dokumentation, dazu HACL*. Die Linux-Pakete enthalten damit gegenüber T001 genau eine Datei mehr, gewollt.
- Der Release-Text nennt sechs Pakete, Windows zuerst in der Anleitung, je Sprache ein ganzer Block.

### T031 – Probebau (Commit `6fcb880`, 22.12.2026)

- Beim ersten Versuch grün: beide Prüf-Jobs und alle vier Bau-Jobs mit Bestandsprüfung und Starttest auf der jeweiligen Architektur; `veroeffentlichen` übersprungen. Keine Bibliothek ohne Eintrag.
- Größe der Artefakte: Windows x64 29,5 MB, ARM64 27,1 MB (SC-006: höchstens 200 MB); Linux x86_64 120,9 MB und aarch64 118,3 MB, jeweils AppImage und tar.gz zusammen.
- Dauer: 29 Minuten (SC-007: höchstens 60), davon 27 Minuten Windows-Tests; ein Bau-Job braucht unter 2 Minuten.
- Pfade: `bauen` bricht bei mehr als 160 Zeichen ab, die Grenze ist also eingehalten. Der längste Pfad und die Fundorte der DLLs stehen nur im Paket und werden beim Handtest (T033) nachgetragen.

### T033 – Handtest auf Windows 11 x64 (Paket aus Commit `6fcb880`, 22.12.2026)

- **Start**: Es kam keine Warnung. Der README-Text bleibt trotzdem, weil sie von Download-Weg und Einstellungen abhängt. Kein Konsolenfenster; Symbol im Explorer, im Fenster und in der Taskleiste. Die Prüfsumme wurde nicht geprüft.
- **Abbild geöffnet**: alle Reiter gefüllt, keine Fehler im Analyse-Log (`alle_typen.dhd`).
- **Sperre**: Zweite Instanz und in VICE angehängtes Abbild ergeben beide „Die ausgewählte DHD-Datei wird bereits von einem anderen Prozess gesperrt.“
- **Lizenzen**: nur Windows-Bestandteile.
- **Legende**: Bei schmalem Fenster fehlen „Print Queue“, „Foreign“ und „Unbekannt“. Entscheidung des Entwicklers: bleibt so.
- **Darstellung, behoben**:
  - Dunkelmodus: Text im Infofeld des Datenträgers weiß auf Hellgrau, auch unter Linux nachstellbar. Unter einem Stylesheet gilt für die Labels die Textfarbe des Systems, nicht die helle Palette der Zeilen; der bisherige Test sah nur die Palette. Jetzt feste Textfarbe, der Test prüft das gezeichnete Bild.
  - Dunkelmodus: Links, Fehler, Hinweise und gedämpfte Einträge in Analyse und DevBlock zu dunkel. Neues Modul `item_delegate.py` zeichnet dort hellere Varianten.
  - Stil `windows11`: Er braucht je Zelle etwa 10 Pixel mehr, als Qt für die Spaltenbreite meldet („Einfa...“). `item_delegate.py` gibt 16 Pixel dazu, nur in diesem Stil. Die Spalte „Nr.“ der Analyse richtet sich nach Einrückung und längster Nummer.
- **Dunkler Grafikbereich**: Er bleibt vorerst hell (Spec 020, FR-017). Entscheidung des Entwicklers: erst das Release, danach eigenes Feature.
- Offen: Handtest ARM64; längster Pfad und Fundorte der DLLs wurden nicht erfasst.
- **Nachprüfung** (Commit `afd3fa2`, 22.12.2026): Zweiter Probebau grün (Lauf 51164126483, knapp 22 Minuten), ebenso `check` und `check_windows`. Der Entwickler hat das neue x64-Paket auf Windows 11 angesehen: Text im Infofeld und Links gut lesbar, Werte und Nummern vollständig in den Spalten.
