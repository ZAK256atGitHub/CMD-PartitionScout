# Research: Testdaten-Generator mit VICE

Grundlage sind die Vorversuche vom 15.12.2026 (`docs/OFFENE_PUNKTE.md`) und die Wegwerf-Prototypen unter `~/.local/share/cmd-partitionscout/spike-vice/`. Die Prototypen werden nicht übernommen, sondern neu geschrieben.

## R1 Paketaufbau und Python-Version

- **Decision**: Das Paket liegt unter `tools/vice_testdata/` mit einem leeren `tools/__init__.py`, damit `python -m tools.vice_testdata` vom Repo-Wurzelordner aus läuft. Die Module haben je eine Aufgabe (siehe plan.md). Das Werkzeug verlangt Python ≥ 3.11, weil es `tomllib` aus der Standardbibliothek braucht.
- **Teile, die die Tests nutzen**: `scrub.py`, `evaluate.py`, `manifest.py` und `expected.py` importieren kein `tomllib` und laufen deshalb auch unter Python 3.10, der Mindestversion der Anwendung. Die Tests finden das Paket über `pythonpath = ["."]` in `[tool.pytest.ini_options]`.
- **Rationale**: Die Vorgabe lautet „nur Standardbibliothek“. Die Anwendung selbst bleibt bei Python ≥ 3.10.
- **Alternatives**: Ein eigenes installierbares Paket über `pyproject.toml` wurde verworfen, weil das Werkzeug nicht ausgeliefert wird. Ein TOML-Parser als Abhängigkeit wurde verworfen, weil er gegen die Vorgabe verstößt.

## R2 Virtueller X-Server und Prozesse

- **Decision**: Das Werkzeug startet `Xvfb` selbst statt `xvfb-run`, und zwar einmal je `build`-Lauf mit `-screen 0 1024x768x24 -nolisten tcp`. Die Bildschirmnummer wählt es frei, indem es `/tmp/.X11-unix/X<n>` und `/tmp/.X<n>-lock` prüft. VICE startet für jeden Schritt neu, mit `DISPLAY=:<n>` und ohne `WAYLAND_DISPLAY`.
- **Prozessgruppen**: Xvfb und jedes VICE laufen mit `start_new_session=True` in einer eigenen Prozessgruppe. Das Aufräumen läuft in dieser Reihenfolge: zuerst VICE über den Monitor-Befehl `$BB` beenden, sonst `SIGTERM` an die Prozessgruppe, nach 3 s `SIGKILL`. Das geschieht in `finally` bzw. über einen Kontextmanager, auch bei `KeyboardInterrupt`.
- **Rationale**: Nach einem `kill` von `xvfb-run` liefen im Vorversuch VICE und Xvfb weiter. Mit eigenen Prozessgruppen trifft das Aufräumen nur Prozesse, die das Werkzeug selbst gestartet hat (SC-006). Ein gemeinsamer Xvfb für alle Schritte spart Startzeit.
- **Alternatives**: `xvfb-run -n -f` wie im Prototyp wurde wegen des Aufräumproblems verworfen. Ein Xvfb je VICE-Start wurde verworfen, weil er langsamer ist und keinen Vorteil bringt.

## R3 Binary Monitor

- **Decision**: Ein eigener Client spricht das Binary-Monitor-Protokoll in API-Version 2 und nutzt die Befehle `$01` (Speicher lesen, auch Speicherbereich 1), `$72` (Tastatur füttern), `$AA` (weiterlaufen), `$BB` (beenden) und `$85` (VICE-Version). Ereignisse mit der Request-ID `$FFFFFFFF` überspringt er. Den Port vergibt er frei, indem er einen Socket an Port 0 bindet, den vergebenen Port übernimmt und den Socket wieder schließt.
- **Rationale**: So hat es im Vorversuch funktioniert (ca. 100 Zeilen). Den VICE-Start mit `-binarymonitor -binarymonitoraddress ip4://127.0.0.1:<port>` versucht das Werkzeug bis zu dreimal, falls der Port inzwischen belegt ist.

## R4 Bildschirm lesen und warten

- **Decision**: `screen.py` liest den Bildschirmspeicher `$0400–$07E7` und wandelt Bildschirmcodes in Text um. Ob ein Zeichen invers ist, merkt es sich getrennt, weil HD-Tools das aktive Feld invers blinken lässt. `wait_for(predicate, timeout)` fragt alle 0,1 s ab. Jede Wartestelle hat eine benannte Zeitgrenze, z. B. 30 s für das Booten und 120 s für `create sys`. Bei Zeitüberschreitung wirft es einen Fehler, der den Bildschirmtext enthält. Der Aufrufer legt dann ein Bildschirmfoto ab (FR-016).
- **Rationale**: Feste Wartezeiten sind im Warp-Modus unnötig und unzuverlässig.

## R5 Sollwerte bei mehr als einer Bildschirmseite

- **Decision**: Nach `LOAD"$=P",8` liest das Werkzeug die geladene Verzeichnisliste direkt als BASIC-Programm aus dem C64-Speicher. Es liest von `$0801` bis zum Programmende (Zeiger `$2D/$2E`) und zerlegt die Zeilen: Zeilennummer = Partitionsnummer, dann Name in Anführungszeichen und Typtext. `LIST` läuft zusätzlich und wird mit den ersten Zeilen des Bildschirms abgeglichen. Den Laufwerksstatus (`73, CMD HD DOS V1.92`) holt ein kurzes BASIC-Programm mit `OPEN15,8,15:INPUT#15,…`. Es läuft vor dem `LOAD`, weil `LOAD` das Programm überschreibt.
- **Rationale**: Der Speicherinhalt ist genau das, was HD-DOS über den Bus geliefert hat. Er stammt also weiterhin vom C64 und nicht vom Parser der Anwendung (FR-018). Er ist vollständig, auch wenn die Tabelle mit 254 Partitionen weit über eine Bildschirmseite hinausgeht (FR-019), und er muss nicht durch die Seiten blättern.
- **Alternatives**: Ausgabe über den VICE-Drucker in eine Datei wurde verworfen, weil die PETSCII-Umwandlung des Druckertreibers unklar ist und ein Gerät mehr gebraucht würde. `LIST` in Abschnitten (`LIST 0-20`, …) mit Lesen des Bildschirms wurde verworfen, weil es langsamer und fehleranfälliger ist.

## R6 Typtexte von `$=P`

- **Decision**: `expected.json` speichert den Typtext genau so, wie er im Verzeichnis steht (z. B. `SYS`, `NAT`). Die Zuordnung zu den Typen der Anwendung steht als Tabelle in `expected.py` und wird beim Erzeugen des Szenarios „alle Typen“ einmal bestätigt. Ein unbekannter Typtext führt zum Abbruch mit Hinweis.
- **Rationale**: Bisher ist aus den Vorversuchen nur `SYS` sicher belegt. Die übrigen Texte zeigt erst der erste Lauf von „alle Typen“. Die Rohtexte bleiben erhalten, damit sich später nachprüfen lässt, ob die Zuordnung stimmt.
- **Ergebnis der Umsetzung**: Der Lauf von „alle Typen“ zeigt die Typtexte `SYS`, `NAT`, `41`, `71`, `81`, `C81`, `PRN` und `FOR`. Zugeordnet sind sie Systempartition, Native, 1541, 1571, 1581, 1581CPM, Print Queue und Foreign; der Parser der Anwendung stimmt damit überein.

## R7 Konfigurationsmodus per Mausklick

- **Decision**: VICE läuft mit `XDG_CONFIG_HOME=<arbeitsordner>/vice-config`, ohne `-default`. Das Werkzeug schreibt dort eine `vice/vicerc`, die Fensterposition und -größe festlegt (`Window0Xpos/Ypos/Width/Height` im Abschnitt `[C64SC]`), sowie Sound `dummy`. Die übrigen Einstellungen kommen als Kommandozeilenoptionen.
- **Klickpunkte**: Sie stehen als `[click]` in der Einstellungsdatei, mit Vorgaben aus dem Vorversuch: Laufwerksanzeige (495, 667), Menüeintrag (413, 560). Klick und Bildschirmfoto laufen über `ctypes` mit `libX11` und `libXtst` (Funktionen `XTestFakeMotionEvent`, `XTestFakeButtonEvent`, `XGetImage`). PNG-Dateien schreibt das Werkzeug mit `zlib`.
- **Erfolgskontrolle**: Nach dem Klick lädt und startet das Werkzeug HD-Tools. Erscheint „HD IS NOT SET FOR RE-CONFIGURATION“, ist das ein Fehlschlag. *Ergebnis der Umsetzung:* HD-Tools zeigt das Hauptmenü auch ohne Konfigurationsmodus. Die Meldung erscheint erst nach der Wahl von „Create“ (Menüpunkt 4), deshalb prüft das Werkzeug dort. Erst wenn das Nummernfeld erscheint, gilt der Klick als erfolgreich (Prüfablauf E bestätigt). Bei einem Fehlschlag legt es Bildschirmfotos vor dem Klick, nach dem Öffnen des Menüs und nach dem Klick im Diagnoseordner ab und bricht ab (FR-014, SC-007).
- **Rationale**: Tastenkürzel, Kommandozeile und Monitor helfen nicht (Vorversuch). Die feste Fenstergeometrie macht die Klickpunkte stabil, und mit der Erfolgskontrolle entsteht kein Abbild ohne Partitionen.
- **Ergebnis der Umsetzung**: VICE 3.9 beachtet `Window0Xpos/Ypos/Width/Height` (0, 0, 800, 700) auch ohne Fenstermanager. Die Klickpunkte bei dieser Geometrie sind (327, 643) für die Laufwerksanzeige und (185, 535) für den Menüeintrag; die Werte aus dem Vorversuch passen dazu nicht mehr. Die vicerc braucht einen Abschnitt `[Version]` mit `ConfigVersion=3.9`, sonst zeigt VICE beim Start einen Warndialog.

## R8 Abläufe in HD-Tools

- **Installation** (`create sys`): `LOAD"CREATE SYS",9`, `RUN`, RETURN, RETURN (Startblock 384), `Y` (Bereich darunter löschen), Warten auf „PRESS RESET ON HD“, dann VICE beenden.
- **Anlegen**: Menüpunkt 4. Danach folgen in fester Feldfolge Nummer, Typ, Blöcke und Name, jeweils mit `+`/`-` und RETURN. Den Namen tippt das Werkzeug ein und schließt mit RETURN ab. „WRITE NEW TABLE TO HD (Y/N)?“ beantwortet es mit `Y`, danach kehrt eine beliebige Taste ins Hauptmenü zurück. Ob ein Feld den gewünschten Wert hat, liest es aus dem Bildschirmtext. Typen in `+`-Reihenfolge: NATV, 1541, 1571, 1581, 81-C, PBUF, FORN. Native wächst in Schritten von 256 Blöcken.
- **Schritte und VICE-Starts**: Alle Partitionen eines Szenarios entstehen in einer einzigen VICE-Sitzung (ein Schritt „Anlegen“). Jeder Schritt (Installation, Anlegen, Auslesen) startet ein frisches VICE (FR-015).
- **Gerät 30**: Das Werkzeug fragt nie Gerät 30 ab. Ob die HD bereit ist, erkennt es am Status von Gerät 8.
- **Ergebnis der Umsetzung**:
  - PBUF und FORN haben wie NATV ein Größenfeld, das mit RETURN bestätigt wird; 1541, 1571, 1581 und 81-C haben keins.
  - Beim Blättern im Nummernfeld überspringt HD-Tools bereits belegte Nummern. Die Zahl der `+`/`-` rechnet das Werkzeug deshalb aus den schon angelegten Nummern aus.
  - Die Eingaben je Partition gehen gebündelt in den Tastaturpuffer; geprüft wird erst die fertige Zeile vor „WRITE NEW TABLE TO HD (Y/N)?“. Stimmt sie nicht, antwortet das Werkzeug mit `N` und bricht ab, ohne die Tabelle zu schreiben. Das senkt die Zeit je Partition von ca. 4 s auf ca. 1,5 s.
  - Menüpunkt 6 (Ende) zeigt „PRESS ANY KEY TO CONTINUE“, erst danach erscheint READY.

## R9 Scrubben über eine Erlaubnisliste

- **Decision**: Das Werkzeug nullt nach einer Erlaubnisliste statt nach einer Sperrliste. Erhalten bleiben, relativ zum CMD-HD-Anfang X·512:
  - der Konfigurationsblock `$400–$5FF`, mit Laufwerkstabelle, Lage der Partitionstabelle und Signatur bei `$5F0`
  - alle Sektoren der Partitionstabelle (je 256 Byte), so wie `read_partition_table` sie liest (`result.sectors[*].byte_offset`)
- **Erzeugte Abbilder** (FR-022): Das Werkzeug nullt den Bereich von Dateianfang bis Ende der Systempartition, ohne die Erlaubnisliste. Die Inhalte der Benutzerpartitionen, die HD-Tools formatiert hat, bleiben stehen.
- **Community-Abbilder** (FR-026): Das Werkzeug nullt die ganze DHD-Datei ohne die Erlaubnisliste. LUN-Dateien nullt es vollständig, ihre Größe bleibt gleich, weil die Anwendung nur Name und Größe auswertet.
- **Rationale**: Mit einer Erlaubnisliste kann kein unbekannter Code-Bereich übrig bleiben, etwa der GEOS-Treiber oder ein Boot-Bereich. `rewrite dos` legt HD-DOS und GEOS über Tabellen im Systemkopf ab; deren Lage muss dafür nicht bekannt sein. Das Ergebnis ist deterministisch (FR-025a), und der Scrub eines bereits gescrubbten Abbilds liefert dasselbe Abbild.
- **Alternatives**: Gezielt nur HD-DOS und GEOS nullen, deren Lage aus dem Systemkopf (`ha+1..3`, `ha+65..67`) gelesen wird, wurde verworfen. Diese Lösung ist fehleranfälliger und lässt unbekannte Bereiche stehen.

## R10 Gleiche Auswertung vor und nach dem Scrubben

- **Decision**: `evaluate.py` bildet ohne Qt und ohne Sperren dieselbe Reihenfolge nach wie `MainWindow._show_disk_set`: Signatur, Konfigurationsblock, Laufwerkstabelle, Partitionstabelle, Anordnung, Aufteilung. Dazu baut es das Analyse-Log mit `build_open_log`. Das Ergebnis vereinfacht es zu einem vergleichbaren Datensatz ohne Pfade und Zeitstempel: X, Felder des Konfigurationsblocks, Slots, Partitionen, Datenträger mit Hinweisen sowie Log-Einträge (Stufe, Text, Werte). `build` und `scrub` vergleichen die Datensätze von roh und gescrubbt und brechen bei einer Abweichung ab (FR-023).
- **Pfadunabhängigkeit**: Beide Fassungen tragen denselben Dateinamen und liegen in verschiedenen Ordnern. So sind auch die Texte unabhängig vom Pfad.
- **Rationale**: Die Tests nutzen denselben Datensatz für FR-029a. Für das Log braucht `build_open_log` einen `OpenAttempt`. `evaluate.py` erzeugt ihn über `ProjectFileManager` mit einem Sperr-Backend, das nichts sperrt, wie in `tests/test_analysis_log.py`.
- **Analyse-Log**: `evaluate.py` liest die Auswertung nur und ändert sie nicht. Neue Schritte in `MainWindow._show_disk_set` müssen dort nachgezogen werden. Das kommt als Hinweis in den Docstring und in CLAUDE.md.

## R11 Reproduzierbarkeit und Ablage

- **Decision**: Das Werkzeug vergleicht die SHA-256 des ungepackten gescrubbten Abbilds und den Inhalt von `expected.json` mit der vorhandenen Fassung.
  - **Gleich**: `.dhd.xz`, `expected.json` und Manifesteintrag bleiben unberührt.
  - **Abweichend**: Es gibt eine Warnung mit den abweichenden Byte-Bereichen aus (zusammengefasst in Bereiche, höchstens 20 aufgezählt), ersetzt die Dateien und vermerkt `abweichung_zur_vorfassung` im Manifest.
- **Komprimieren**: `lzma` mit `FORMAT_XZ`, `CHECK_CRC64` und `preset=9`. Die Anwendung liest nur die entpackte Fassung. Das Werkzeug vergleicht ungepackt, weil sich der xz-Strom zwischen Versionen von liblzma ändern kann.
- **Schreiben**: Neue Dateien entstehen als `*.tmp` im Zielordner und werden mit `os.replace` eingesetzt, das Manifest zuletzt (FR-025).
- **Risiko**: HD-Tools könnte beim Formatieren Disk-IDs oder Zeitstempel in Benutzerpartitionen schreiben. Das zeigt sich in der Warnung beim zweiten Lauf (SC-010). Abhilfe wäre dann, diese Bytes beim Scrubben zusätzlich zu nullen.
- **Ergebnis der Umsetzung**: `leer`, `alle_typen` und `hinter_dateiende` lieferten beim Neuaufbau mit derselben VICE-Version ein byte-identisches Abbild (`UNVERÄNDERT`). Für `volle_tabelle` kam ohne Gegenmaßnahme nur der erste von sechs Läufen durch, die übrigen brachen wegen eines Hängers ab (siehe unten). Mit dem VICE-Neustart bei Hängern lief der Neuaufbau durch: drei Neustarts (bei den Partitionen 62, 73 und 189), Ergebnis `UNVERÄNDERT`, also byte-identisch. Ein Neustart von VICE mitten im Anlegen ändert am Abbild nichts.
- **Hänger in HD-Tools**: Gelegentlich bleibt HD-Tools nach der Wahl von „Create“ bei „READING PARTITION TABLE“ stehen. Manchmal geht es nach 54–186 s weiter, manchmal gar nicht mehr (300 s ohne Fortschritt). Betroffen waren zufällige Partitionen (7, 73, 87, 90, 113), etwa einmal auf 50–100 Anlegevorgänge. Die kurzen Szenarien trifft das praktisch nie, `volle_tabelle` mit 254 Anlegevorgängen fast immer. Beim Hänger ist noch nichts geschrieben; das Werkzeug bricht sauber ab, `test_data/real/` bleibt unverändert.
  - Die VirtualBox-VM ist am selben Nachmittag mehrmals eingefroren. Das erklärt die Hänger aber nicht, denn sie traten auch ohne Einfrieren auf.
  - Versuch mit seltenerem Abfragen des Bildschirms (`CMDPS_VICE_POLL_SECONDS=0.5` statt 0,1 s): zwei Läufe, beide hingen (Partition 7 und 73). Das häufige Anhalten der Emulation durch den Monitor ist damit als Ursache unwahrscheinlich. Vermutet wird ein seltener Fehler in der CMD-HD-Emulation von VICE 3.9 oder im Zusammenspiel von HD-Tools und HD-DOS.
  - Versuch mit Neustart von HD-Tools vor jeder Partition (Menüpunkt 6, neu laden, VICE läuft weiter): Der Konfigurationsmodus bleibt erhalten, jeder Neustart kostet ca. 2,8 s. Der Hänger trat trotzdem auf, schon bei `alle_typen` nach fünf Partitionen. Er hängt also nicht davon ab, wie lange HD-Tools läuft. Der Versuch wurde wieder ausgebaut.
  - **Decision**: Erscheint nach der Wahl von „Create“ 60 s lang kein Nummernfeld (`HANG_TIMEOUT`), meldet `create_partition` einen `HangError`. Der Ablauf beendet VICE, startet es frisch, schaltet wieder in den Konfigurationsmodus und legt dieselbe Partition erneut an, höchstens 20-mal je Szenario (`MAX_HANG_RESTARTS`). Das ist sicher, weil bis zu diesem Punkt nur „4“ getippt wurde und die Tabelle unverändert ist. Für die übrigen Schritte beim Anlegen, bei denen schon geschrieben wird, bleibt es bei 300 s und Abbruch (`CREATE_TIMEOUT`).

## R12 Einstellungen und Arbeitsordner

- **Decision**: Das Werkzeug ergänzt die vorhandene Datei `~/.config/cmd-partitionscout/vice_testdata.toml` um zwei Abschnitte:
  - `[paths] workdir`, Vorgabe `~/.local/share/cmd-partitionscout/vice_testdata`, mit den Unterordnern `raw/`, `diag/`, `vice-config/` und `tmp/`
  - `[click]` mit den Klickpunkten
- **Umgebungsvariablen**: Sie haben Vorrang vor der Datei. `CMDPS_VICE_TESTDATA_CONFIG` nennt die Einstellungsdatei, `CMDPS_VICE_<ABSCHNITT>_<SCHLÜSSEL>` überschreibt einzelne Werte, z. B. `CMDPS_VICE_HD_SYSTEM_SYSTEM_DISK`.
- **Prüfung der Voraussetzungen** (FR-005), jeweils mit Pfad und Abhilfe gemeldet:
  - Programme `x64sc` und `Xvfb`
  - Bibliotheken `libX11.so.6` und `libXtst.so.6`
  - ROM-Dateien (`C64/kernal-901227-03.bin`, `C64/basic-901226-01.bin`, `C64/chargen-901225-01.bin`, `DRIVES/bootromCMDHD-v2-80.bin`, `DRIVES/dos1541ii-251968-03.bin`) unter `user_rom_dir`
  - die System-Disk
  - die VICE-Version: bei Abweichung von 3.9 nur eine Warnung

## R13 Szenarien

- **Decision**: Die Szenarien sind TOML-Dateien in `tools/vice_testdata/scenarios/`. Die Dateinamen enthalten keine Leerzeichen: `leer.toml`, `alle_typen.toml`, `volle_tabelle.toml`, `hinter_dateiende.toml`. Den Szenarionamen bildet der Dateiname.
- **Ausgangsdatei**: Sie ist bei allen Szenarien eine genullte Datei fester Größe, Vorgabe 32 MiB, angelegt mit `-drive8fixedsize 0`, damit VICE sie nicht auffüllt.
- **Volle Tabelle**: Partitionen 1–254, alle Native mit 256 Blöcken, Namen `P001` … `P254`. Das sind ca. 16 MiB Nutzdaten.
- **Hinter Dateiende**: Ausgangsdatei 4 MiB. Angelegt werden Native mit 4096 Blöcken und danach eine 1581-Partition, die über das Dateiende hinausreicht. Dass sie das tatsächlich tut, prüft das Werkzeug nach dem Anlegen (FR-008). Plan B, falls VICE die Datei beim Anlegen oder Formatieren vergrößert: Ausgangsgröße verkleinern oder die Reihenfolge der Partitionen ändern, z. B. die 1581-Partition zuletzt und ohne vorausgehende Native-Partition, die beschrieben wird. Das Ergebnis wird hier nachgetragen.
- **Alle Typen**: Je ein Typ wird angelegt, in einer Reihenfolge, die von der Nummernfolge abweicht.
- **Risiko Laufzeit**: Bei 254 Anlegevorgängen zu je ca. 1–2 s (Warp) liegt „volle Tabelle“ bei ca. 4–8 min (SC-001: 10 min für alle vier). Die Zeit wird beim ersten Lauf gemessen. Reicht sie nicht, lässt sich der Tastaturpuffer stärker nutzen: eine ganze Eingabefolge je Partition, statt auf jedes Feld zu warten.
- **Ergebnis der Umsetzung**:
  - *Hinter Dateiende*: VICE nimmt die Plattengröße bei `-drive8fixedsize 0` aus der Dateigröße, eine kleine Ausgangsdatei reicht deshalb nicht. Das Szenario hat dafür das Feld `disk_size` (8 MiB): Das Werkzeug startet VICE mit `-drive8fixedsize` gleich dieser Größe, die Datei selbst bleibt 1 MiB (`image_size`). Angelegt werden 1 WORK (Native, 256 Blöcke) und 2 D81 (1581). Partition 2 endet bei 1155072 Bytes, also hinter dem Dateiende. Die Datei wächst dabei nicht. Plan B war nicht nötig.
  - *Laufzeit*: Mit gebündelten Eingaben braucht eine Partition ca. 1,5 s, bei voller Tabelle steigt das bis auf ca. 2,2 s für die letzten Nummern. „volle_tabelle“ dauert ca. 7,7 min (Installation ca. 10 s, 254 Partitionen ca. 449 s); die übrigen drei Szenarien dauern je ca. 20–40 s.
  - *Laufzeit mit Hängern*: Mit drei VICE-Neustarts dauerte `volle_tabelle` 13,6 min (254 Partitionen in 801 s). Dazu kommen Pausen, nach denen HD-Tools von selbst weiterläuft (bis 60 s). `build --all` braucht damit ca. 10–16 min; SC-001 (höchstens 10 min) wird nur ohne Hänger erreicht.
  - *Größe*: Die gescrubbten Abbilder sind mit xz 0,6–6,5 KB groß, alle vier zusammen unter 20 KB (SC-005).

## R14 Test-Hilfe

- **Decision**: Ein neues Modul `tests/real_images.py` stellt die Liste der Szenarien aus dem Manifest bereit, außerdem `unpack(name, tmp_path) -> Path` und `expected(name) -> dict`. Dazu kommt ein neues `tests/conftest.py` mit der Fixture `real_image`, einer Fabrik: `real_image("leer")` liefert Pfad und Sollwerte. Entpackt wird mit `lzma` in den `tmp_path` des Tests.
- **Die Prüfungen sind auf drei Testmodule verteilt**:
  - `tests/test_real_images.py`, neu, mit Parametrisierung über alle Szenarien:
    - Partitionen gegen die Sollwerte (FR-029)
    - Signatur, Konfigurationsblock und Laufwerkstabelle erkannt, Log ohne Fehler, Hinweise genau wie erwartet (FR-029a)
    - Prüfsumme und Nullbereiche gegen das Manifest (FR-030)
  - `tests/test_scrub.py`, neu: `scrub` an einer Kopie von `test_data/drive56.dhd` (FR-027a)
  - Die acht Tests zu `empty_x64sc_.dhd` stellt die Umsetzung auf die Fixture um, mit den Szenarien „hinter Dateiende“ und „alle Typen“. Werte, die nur in `empty_x64sc_.dhd` vorkommen, ersetzen die Tests durch Werte aus dem Manifest bzw. aus `expected.json`, etwa die Namen `65280`/`2`/`1581` oder Dateigröße 34094080.

## R15 Ersatz für die Tests zu `empty_x64sc_.dhd`

| Bisheriger Test | Sachverhalt | Neues Szenario |
|---|---|---|
| `test_main_window::test_empty_x64sc_table_matches_dirmaster_reference` | Partitionszeilen der Tabelle | „alle Typen“, Zeilen gegen `expected.json` |
| `test_main_window::test_empty_x64sc_last_partition_is_marked_as_truncated` | CMD-HD-Markierung im Systemblock, letzte Partition gekürzt | „hinter Dateiende“ |
| `test_main_window::test_empty_x64sc_shows_a_shortened_not_stored_area` | gekürzter Bereich „nicht gespeichert“ bis zum Tabellenende | „hinter Dateiende“ (Tabellenende aus dem Konfigurationsblock statt fest 8388607) |
| `test_disk_set::test_real_empty_x64sc_drive_map_ends_at_table_end` | Laufwerkstabelle endet am Tabellenende | „leer“ |
| `test_disk_set::test_real_empty_x64sc_layout` | Anordnung mit Partition hinter dem Dateiende | „hinter Dateiende“ |
| `test_partition_table` (Zeile 390) | Partitionstabelle eines echten Abbilds | „alle Typen“ |
| `test_analysis_log::test_real_empty_x64sc` | Log: Endmarke in Slot 1, Slots 2–55 hinter der Endmarke | „leer“ |
| `test_dev_block::test_real_empty_x64sc_config_block` | Endmarke Slot 1, Geräteadresse 12 | „leer“ |

Die drei Tests zu `drive56/` bleiben unverändert und werden weiter übersprungen (FR-032).
