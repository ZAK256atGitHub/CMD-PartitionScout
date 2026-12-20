# Testdaten-Generator (`tools/vice_testdata`)

Dieses Werkzeug erzeugt echte CMD-HD-Abbilder (`.dhd`) für die Tests von CMD PartitionScout. Die Strukturen darin schreibt echtes CMD-HD-DOS bzw. HD-Tools im Emulator VICE, nicht unser eigener Code. Die Sollwerte liefert der emulierte C64 selbst (`LOAD"$=P",8`). So prüfen die Tests den Parser gegen eine unabhängige Quelle.

Das Werkzeug ist ein Entwicklerwerkzeug und gehört nicht zur ausgelieferten Anwendung. Die Testsuite braucht es nicht: Sie nutzt nur die eingecheckten Ergebnisse unter `test_data/real/`. Erzeugt wird nur von Hand, nie in pytest oder CI.

Spezifikation: `specs/021-vice-testdaten-generator/`, gelöschte Partitionen: `specs/022-vice-geloeschte-partitionen/`, Plattengrößen, Startblock und Reste in Folgesektoren: `specs/023-vice-groessen-startversatz/`.

## Voraussetzungen

| Was | Hinweis |
|---|---|
| Linux mit X11-Bibliotheken | `libX11.so.6`, `libXtst.so.6` (für Bildschirmfoto und Mausklick) |
| Python ≥ 3.11 | nur Standardbibliothek; die Anwendung selbst braucht Python ≥ 3.10 |
| VICE 3.9 (`x64sc`) | andere Versionen laufen evtl., das Werkzeug warnt dann |
| Xvfb | virtueller X-Server, z. B. Paket `xvfb` |
| ROM-Dateien | unter `~/.local/share/vice` mit den Standardnamen von VICE 3.9: `C64/kernal-901227-03.bin`, `C64/basic-901226-01.bin`, `C64/chargen-901225-01.bin`, `DRIVES/bootromCMDHD-v2-80.bin` (CMD-HD-Boot-ROM v2.80) und `DRIVES/dos1541ii-251968-03.bin` (bzw. `DRIVES/dos1581-318045-02.bin` für eine System-Disk als D81) |
| HD-System-Disk | D64/D81 mit HD-DOS 1.92, `create sys` und `hd-tools.64` (HD-Tools 1.12) |

ROMs und System-Disk sind urheberrechtlich geschützt. Sie liegen außerhalb des Projekts und werden nie eingecheckt.

## Einstellungsdatei

Die Einstellungsdatei liegt unter `~/.config/cmd-partitionscout/vice_testdata.toml`, außerhalb des Repos. Mit `CMDPS_VICE_TESTDATA_CONFIG` lässt sich ein anderer Pfad angeben.

```toml
[vice]
x64sc = "/usr/bin/x64sc"
user_rom_dir = "~/.local/share/vice"

[hd_system]
system_disk = "~/.local/share/cmd-partitionscout/hd-system/hdutils.d64"
system_disk_drive_type = 1541          # 1541 (D64) oder 1581 (D81)

[paths]                                # optional
workdir = "~/.local/share/cmd-partitionscout/vice_testdata"   # Rohabbilder, Diagnose, VICE-Konfiguration
xvfb = "Xvfb"

[click]                                # optional; Klickpunkte für Konfigurations- und Installationsmodus
drive_led = [327, 643]                 # Laufwerksanzeige „8“ in der Statusleiste
config_item = [185, 535]               # Menüeintrag „Reset drive #8 to Configuration Mode“
install_item = [185, 562]              # Menüeintrag „Reset drive #8 to Installation Mode“ (Spec 026)
```

Jeder Wert lässt sich mit einer Umgebungsvariablen `CMDPS_VICE_<ABSCHNITT>_<SCHLÜSSEL>` überschreiben, z. B. `CMDPS_VICE_HD_SYSTEM_SYSTEM_DISK=/pfad/disk.d64` oder `CMDPS_VICE_CLICK_DRIVE_LED="330,640"`. Der Arbeitsordner darf nicht im Repo liegen. `CMDPS_VICE_POLL_SECONDS` ändert, wie oft das Werkzeug den C64-Bildschirm abfragt (Vorgabe 0,1 s); gedacht für die Fehlersuche. Ebenfalls nur für die Fehlersuche: `CMDPS_VICE_WARP=0` startet VICE ohne Warp-Modus, `CMDPS_VICE_TIMEOUT_FACTOR` verlängert dann alle Wartezeiten (z. B. `10`). Ohne Warp speichert die emulierte HD die mit HD-Tools angelegten Partitionen nicht, der Build bricht deshalb ab; siehe `docs/VICE_HAENGER_CMD_HD.md`.

## Befehle

Alle Befehle werden aus dem Wurzelordner des Repos aufgerufen.

```text
python -m tools.vice_testdata build --list                 # Szenarien auflisten
python -m tools.vice_testdata build leer                   # ein Szenario erzeugen
python -m tools.vice_testdata build --all                  # alle Szenarien
python -m tools.vice_testdata scrub QUELLE.dhd ZIELORDNER  # Community-Abbild scrubben (--xz, --force)
```

`build` prüft zuerst alle Voraussetzungen und Szenariodateien. Fehlt etwas, startet kein VICE (Exit-Code 2). Je Szenario läuft dann:

1. Leere Ausgangsdatei anlegen und HD-DOS mit `create sys` installieren.
2. Konfigurationsmodus einschalten und die Schritte des Szenarios mit HD-Tools ausführen (Partitionen anlegen bzw. löschen).
3. Laufwerksstatus und `$=P` vom C64 lesen.
4. Scrubben und prüfen, dass die Anwendung vorher und nachher dasselbe auswertet.
5. Ablegen unter `test_data/real/`.

Jeder Schritt startet ein frisches VICE. Ergibt ein Neuaufbau byte-identische Dateien, meldet das Werkzeug `UNVERÄNDERT` und lässt alles stehen. Weicht das Ergebnis ab, warnt es mit den abweichenden Byte-Bereichen.

Exit-Codes: 0 = alles erfolgreich, 1 = ein Szenario fehlgeschlagen, 2 = Aufruf- oder Voraussetzungsfehler, 130 = Abbruch mit Strg+C.

Bei einem Fehler legt das Werkzeug einen Diagnoseordner unter `<workdir>/diag/` an. Darin stehen `fehler.txt` (mit dem letzten Bildschirminhalt), Bildschirmfotos und `vice.log`. Das Rohabbild bleibt unter `<workdir>/raw/`.

## Szenarien

Die Szenarien liegen als TOML in `scenarios/`. Der Dateiname ist der Szenarioname.

```toml
description = "Alle Partitionstypen"
image_size = "32 MiB"              # Größe der Ausgangsdatei
disk_size = "8 MiB"                # optional: Plattengröße, die VICE meldet (-drive8fixedsize)
start_block = 384                  # optional: Startblock für create sys (Vorgabe 384)
expect_beyond_end = false          # optional: letzte Partition muss über das Dateiende reichen
expected_hints = []                # Teiltexte der Hinweise, die das Analyse-Log zeigen soll

[[partition]]                      # Reihenfolge = Reihenfolge des Anlegens
number = 3                         # 1–254
name = "NATIVE"                    # 1–16 Zeichen: A–Z 0–9 Leerzeichen . - _
type = "native"                    # native | 1541 | 1571 | 1581 | 1581cpm | printbuffer | foreign
blocks = 512                       # nur bei native: Vielfaches von 256 (Blöcke zu 256 Byte wie in HD-Tools)
```

### Plattengröße und Startblock

Die Plattengröße ist `disk_size`, falls gesetzt, sonst `image_size`. Eine Obergrenze prüft das Werkzeug nicht. Eingecheckt sind Platten von 1 MiB bis 256 MiB.

`start_block` legt fest, an welchem Block `create sys` das System anlegt (Spec 023). Laut BASIC-Listing von `create sys` v1.12 gilt:

- Der Startblock ist ein Vielfaches von 128, von 0 bis 32640.
- Dahinter müssen mindestens 2048 Blöcke frei bleiben: `start_block ≤ Plattengröße in Blöcken − 2048`. Bei der Vorgabe 384 braucht die Platte also mindestens 2432 Blöcke (ca. 1,2 MiB).

Das prüft das Werkzeug beim Laden und meldet Verstöße mit Feld `start_block`, bei der Vorgabe 384 mit Feld `image_size` bzw. `disk_size`. Die Signatur der CMD-HD liegt dann bei `start_block · 512 + $5F0`, X ist also gleich dem Startblock.

In `create sys` stellt das Werkzeug den Startblock mit `+`/`-` ein. Es drückt jede Taste einzeln und wartet, bis der neue Wert unter „SYSTEM STARTING BLOCK =“ steht. `+` läuft hinter dem größten zulässigen Wert auf 0 um. Bei Startblock 0 fragt `create sys` nicht „CLEAR AREA BELOW SYSTEM?“.

**Sollwerte**: Nur bei Szenarien mit `start_block` steht `scenario_values.start_block` in der `expected.json`. Die bisherigen Sollwerte bleiben damit byte-gleich.

### Schritte: anlegen und löschen

Statt `[[partition]]` kann ein Szenario eine Folge von Schritten beschreiben (Spec 022). Eine Datei enthält entweder `[[partition]]` oder `[[step]]`, nie beides.

```toml
[[step]]
action = "create"                  # anlegen: Schlüssel wie bei [[partition]]
number = 2
name = "MITTE"
type = "native"
blocks = 512

[[step]]
action = "delete"                  # löschen: nur die Nummer
number = 2
```

Die Schritte laufen in Dateireihenfolge. Beim Laden spielt das Werkzeug sie auf den belegten Nummern ab und meldet Fehler mit Datei, Schritt und Grund, bevor VICE startet:

- Löschen der Partition 0
- Löschen einer Nummer, die zu diesem Zeitpunkt nicht belegt ist (auch zweimal hintereinander)
- Anlegen einer belegten Nummer
- unbekannte Schlüssel oder Werte außerhalb der Bereiche

Den Namen einer zu löschenden Partition ermittelt das Werkzeug aus den vorigen Schritten. Eine gelöschte Nummer darf wieder angelegt werden.

**Sollwerte**: `scenario_values.partitions` enthält die nach allen Schritten belegten Partitionen in Anlegereihenfolge. Nur bei Szenarien mit `[[step]]` kommen `scenario_values.steps` und `scenario_values.deleted` dazu. `deleted` nennt die am Ende gelöschten und nicht wieder belegten Nummern mit ihrem letzten Namen. Die Liste `$=P` des C64 zeigt keine Reste, deshalb stammen diese Werte aus den Schritten.

**Löschen in HD-Tools** (Menüpunkt 5):

1. HD-Tools wählt die kleinste belegte Nummer vor. `+` und `-` springen zur nächsten bzw. vorigen belegten Nummer, freie Nummern und Reste werden übersprungen.
2. Nach `RETURN` fragt HD-Tools „DELETE THIS PARTITION? (Y/N)“ und zeigt die Zeile weiter an. Dort prüft das Werkzeug Nummer und Name. Weichen sie ab, antwortet es mit `N` und bricht ab. In dieser Zeile steht die Nummer rechtsbündig ohne führende Nullen, und der Name ist mit `$A0` aufgefüllt, das auf dem Bildschirm wie `.` aussieht.
3. Nach `Y` rückt HD-DOS die folgenden Partitionen samt Daten nach vorne, es bleibt keine Lücke. Der gelöschte Eintrag bleibt als Rest in der Tabelle: Typ `00`, Name, Start und Größe unverändert. Sein Start zeigt danach oft in eine andere Partition.
4. Neue Partitionen hängt HD-Tools hinten an. Beim Anlegen gilt ein Rest als freie Nummer.

### Mehrere Laufwerke (`[[drive]]`)

Weitere SCSI-Laufwerke liegen als LUN-Dateien `<szenario>.s<ID><LUN>` neben der DHD-Datei (Spec 024). VICE bindet sie beim Anhängen der DHD-Datei selbst ein.

```toml
[[drive]]                          # Reihenfolge = Reihenfolge in der Laufwerkstabelle
id = 1                             # SCSI-ID 0–6
lun = 0                            # LUN 0–7; ID 0/LUN 0 ist die DHD-Datei selbst
size = "3 MiB"                     # Dateigröße, Vielfaches von 512
in_table = true                    # optional (Vorgabe true); false: Datei liegt nur daneben

drives_before_steps = 2            # optional: nur die ersten 2 Laufwerke vor den Partitionen eintragen, Rest danach
delete_fails = true                # optional, nur mit [[step]]: Löschschritte am Ende ändern die Tabelle nicht
```

Geprüft wird beim Laden: ID und LUN im Bereich, nicht 0/0, nicht doppelt, Größe, höchstens 54 weitere Laufwerke mit `in_table` (die Laufwerkstabelle hat 55 Plätze und die Endmarke).

**Laufwerke eintragen mit „add drive“**: `create sys` trägt nur ID 0/LUN 0 ein, und HD-Tools 1.12 hat keinen Menüpunkt dafür. Das Werkzeug nutzt deshalb „add drive“ v2.00 von der System-Disk, je Laufwerk ein Durchgang mit frischem VICE im Konfigurationsmodus:

1. Alle LUN-Dateien werden sparse in `<workdir>/luns/<szenario>/` angelegt, nicht neben der DHD-Datei.
2. Vor jedem Durchgang kommt genau die Datei des nächsten Laufwerks neben die DHD-Datei.
3. `LOAD"ADD DRIVE",9`, `RUN`, RETURN, `A`. „add drive“ durchsucht den SCSI-Bus in ID/LUN-Reihenfolge und nimmt das erste Laufwerk, das noch nicht in der Tabelle steht. Weil nur ein neues sichtbar ist, folgt die Tabelle der Reihenfolge der Szenariodatei, auch wenn sie nicht der ID/LUN-Reihenfolge entspricht.
4. Vor `Y` prüft das Werkzeug ID, LUN und Größe in der Zeile „DRIVE FOUND“; weichen sie ab, antwortet es `N` und bricht ab.
5. „add drive“ hängt das Laufwerk hinten an die Laufwerkstabelle (bei `X·512 + $500`) an, sein Startblock ist der bisherige Start der Endmarke. Das Werkzeug liest danach die angezeigte Tabelle „CURRENTLY RECOGNIZED SCSI DRIVES“.

Dateien mit `in_table = false` kommen erst nach dem letzten Durchgang dazu. Ein Durchgang dauert ca. 8 s.

**Volle Laufwerkstabelle**: HD-Tools 1.12 findet das Ende der Platte nur, wenn hinter der Endmarke noch ein freier Platz kommt. Mit 55 Laufwerken steht die Endmarke im letzten Platz, und HD-Tools meldet „BLOCKS AVAILABLE:-1056 / INSUFFICIANT SPACE AVAILABLE“. Solche Szenarien tragen mit `drives_before_steps` zuerst nur die Laufwerke ein, auf denen Partitionen liegen sollen, legen die Partitionen an und tragen dann die übrigen Laufwerke ein (`viele_luns`).

**Sollwerte**: Nur bei Szenarien mit `[[drive]]` stehen `c64.drives` (Tabelle, wie „add drive“ sie nach dem letzten Durchgang zeigt) und `scenario_values.drives` (ID, LUN, Größe, `in_table`) in der `expected.json`. Weicht die Tabelle von der Szenariodatei ab, legt das Werkzeug nichts ab.

**Partitionen über Laufwerksgrenzen**: HD-Tools nutzt den Platz aller eingetragenen Laufwerke und legt Partitionen lückenlos in Blockreihenfolge, also in Tabellenreihenfolge der Laufwerke, auch über Laufwerksgrenzen.

**Löschfehler über Laufwerksgrenzen** (VICE 3.9, Boot-ROM 2.80, HD-DOS 1.92; `specs/024-vice-mehrere-luns/research.md`, R8):

- Das Löschen klappt nur, wenn die nachrückenden Daten jeweils innerhalb eines Laufwerks gelesen und geschrieben werden. Beispiel `luns_loeschen`: Partitionen rücken von `.s10` in die DHD-Datei.
- Reicht der Quell- oder Zielbereich über eine Laufwerksgrenze, bricht HD-DOS nach den ersten Blöcken ab. Die Daten sind dann teilweise verschoben, die Partitionstabelle ist unverändert, und HD-Tools meldet trotzdem „PARTITION DELETED.“.
- Szenarien, die das festhalten, setzen `delete_fails = true` (`luns_loeschfehler`).

### Laufwerk entfernen (`[[remove_drive]]`, Spec 027)

```toml
[[remove_drive]]                   # nach allen Partitionen und Laufwerken, in Dateireihenfolge
id = 1
lun = 0
```

Geprüft wird beim Laden: nur mit `[[drive]]`, nur `id` und `lun`, Bereiche wie bei `[[drive]]`, nicht ID 0/LUN 0 (das Systemlaufwerk lehnt „add drive“ ab), nur Laufwerke aus `[[drive]]` mit `in_table = true`, keines doppelt. Nicht zusammen mit `[[install]]`.

Je Eintrag ein Durchgang mit frischem VICE im Konfigurationsmodus: `LOAD"ADD DRIVE",9`, `RUN`, RETURN, `R`, die Warnung „CONTINUE (Y/N)?“ mit `Y`. In der Auswahl bewegt das Werkzeug den Cursor mit CRSR runter, Taste für Taste, bis er auf dem Platz des Laufwerks steht, und drückt RETURN. Bei der Rückfrage „REMOVE DEV. *d* LUN. *l*“ prüft es ID und LUN; weichen sie ab, antwortet es `N` und bricht ab, sonst `Y`. Danach liest es die Tabelle hinter „DRIVE HAS BEEN REMOVED.“. Die Markierung des Cursors (`_`, vom Bildschirm-Dekoder als `<` gelesen) bleibt dort hinter einem Platz stehen und wird übergangen. Ein Durchgang dauert ca. 10–15 s.

Was „add drive“ v2.00 dabei tut (`specs/027-vice-laufwerk-entfernen/research.md` R1–R3):

- Die folgenden Laufwerke rücken in der Laufwerkstabelle einen Platz nach vorn, ihre Startblöcke sinken um die Größe des entfernten Laufwerks; die Endmarke rückt mit. Nur diese Bytes ändern sich.
- Die Partitionstabelle bleibt unverändert. Ihre Starts zeigen danach auf andere Daten; Partitionen auf dem entfernten und den folgenden Laufwerken sind ungültig, wie die Warnung von „add drive“ sagt.
- HD-DOS meldet sich danach normal und listet in `$=P` alle Partitionen, mit und ohne die Datei des entfernten Laufwerks.

Die Datei des entfernten Laufwerks bleibt neben der DHD-Datei und wird mit eingecheckt; die Anwendung zeigt sie als „nicht in Laufwerkstabelle“. **Sollwerte**: `c64.drives` ist die Tabelle nach dem letzten Entfernen, dazu kommt `scenario_values.removed_drives` (nur bei `[[remove_drive]]`). Nach einem Neustart wegen eines Hängers liest das Werkzeug die Tabelle aus der Datei, wenn das Laufwerk dort schon fehlt, und meldet „Laufwerkstabelle aus der Datei gelesen“.

### Zwei Installationen (`[[install]]`, Spec 026)

Ein Szenario kann zwei Installationen von HD-DOS beschreiben, je mit Startblock und eigenen `[[install.partition]]` bzw. `[[install.step]]`. `install_mode` legt fest, wie das Abbild entsteht:

```toml
install_mode = "compose"           # oder "reinstall"

[[install]]
start_block = 384

[[install.partition]]
number = 1
name = "ALT"
type = "native"
blocks = 256

[[install]]
start_block = 4096
# nur bei reinstall:
# clear_below = false              # „CLEAR AREA BELOW SYSTEM?“ mit N beantworten
# expect_error = "WRITE ERROR 4"   # erwarteter Abbruch von rewrite dos; dann keine Partitionen
```

- **compose**: Jede Installation wird auf eigener leerer Platte gebaut. Danach setzt das Werkzeug das Abbild zusammen: unterhalb des oberen Startblocks die untere Installation, ab dort die obere. Endet eine Partition der unteren Installation nicht unterhalb des oberen Startblocks, bricht der Bau ab. `$=P` liest es vom zusammengesetzten Abbild.
- **reinstall**: Nach der ersten Installation setzt das Werkzeug die HD über das Laufwerksmenü in den Installationsmodus und führt `create sys` ein zweites Mal aus. Im normalen Betrieb meldet `create sys` sonst `?DEVICE NOT PRESENT`, weil es Gerät 30 anspricht. Ein anderes Ende als erwartet bricht den Bau ab.
- `[[install]]` schließt `start_block`, `[[partition]]`, `[[step]]` und `[[drive]]` auf oberster Ebene aus. Der zweite Startblock muss über dem ersten liegen.

Befunde aus dem Vorversuch (`specs/026-vice-altes-system/research.md` R1–R4):

- Von zwei vollständigen Systemen bootet HD-DOS das untere (niedrigste Signatur). Die Anwendung wählt dasselbe und nennt jedes weitere als Hinweis „weitere Signatur“.
- `create sys` mit `N` bei „CLEAR AREA BELOW SYSTEM?“ legt kein brauchbares zweites System an. HD-DOS läuft im Installationsmodus noch auf dem alten System und schreibt die neue Partitionstabelle dorthin (die alten Partitionen sind danach weg). `rewrite dos` bricht dann mit `WRITE ERROR 4` ab. Danach antwortet die HD nicht mehr, und die Sollwerte halten `drive_status = "keine Antwort"` fest.
- Mit `Y` löscht `create sys` den ganzen Bereich unter dem neuen System, also auch das alte System.

| Szenario | Inhalt |
|---|---|
| `leer` | nur HD-DOS installiert |
| `alle_typen` | je eine Partition jedes Typs, außer der Nummernfolge angelegt |
| `volle_tabelle` | alle 254 Nummern belegt |
| `hinter_dateiende` | letzte Partition reicht über das Dateiende (`disk_size`) |
| `geloescht` | 5 angelegt, 2 (Mitte), 5 (Ende) und 3 (Mitte) gelöscht, 2 wiederverwendet, 6 neu; Reste 3 und 5 |
| `klein` | sehr kleine Platte (2 MiB) mit 1541, 1581 und Native |
| `gross` | große Platte (256 MiB): vier Native à 8 MiB, danach Partitionen hinter 32 MiB |
| `start_null` | Startblock 0, fünf Partitionen verschiedener Typen |
| `start_hoch` | Startblock 4096, dieselben Partitionen wie `start_null` |
| `folgesektoren` | Reste in Sektor 1 (neben belegten Einträgen) und Sektor 2 (nur Reste) der Partitionstabelle |
| `luns_grenze` | zwei weitere Laufwerke in gemischter Reihenfolge (1/0 vor 0/1), zwei Partitionen über Laufwerksgrenzen |
| `luns_loeschen` | Partition über die Grenze gelöscht, die folgenden rücken von `.s10` in die DHD-Datei; danach neue Partition über die Grenze |
| `luns_loeschfehler` | Löschfehler: kleine erste Partition gelöscht, HD-DOS bricht beim Nachrücken über die Grenzen ab (`delete_fails`) |
| `luns_entfernt` | wie `luns_grenze`, danach ID 1/LUN 0 mit „add drive“ entfernt; `.s10` bleibt daneben, die Partitionstabelle unverändert |
| `viele_luns` | Nachbau von `drive56`: 55 Laufwerke in gemischter Reihenfolge in der Tabelle, `.s67` außerhalb; ca. 1,6 GB |
| `altes_system` | altes System bei 384 (Partition ALT) unter neuem System bei 4096 (NEU, NEU81), zusammengesetzt; HD-DOS zeigt ALT |
| `neuinstallation_abgebrochen` | zweites `create sys` bei 4096 mit `N`: `WRITE ERROR 4`, alte Tabelle überschrieben, HD antwortet nicht |
| `start_max` | Startblock 32640, die Obergrenze von `create sys` |

Dauer je Lauf (Spec 023, gemessen am 16.12.2026): `klein` ca. 24 s, `start_null` ca. 28 s, `start_hoch` ca. 33 s, `folgesektoren` ca. 45 s, `gross` ca. 90 s. Einzelne Schritte dauerten gelegentlich deutlich länger, ohne dass sich das Ergebnis änderte.

Dauer je Lauf (Spec 024, gemessen am 16.12.2026): `luns_grenze` ca. 50 s, `luns_loeschen` ca. 60 s, `luns_loeschfehler` ca. 65 s, `viele_luns` ca. 15–23 min (davon ca. 14–21 min für die 54 Durchgänge von „add drive“). Lange Ausreißer einzelner Durchgänge (bis über 200 s) kamen von Aussetzern der VM, nicht von VICE (siehe `docs/OFFENE_PUNKTE.md`).

Dauer je Lauf (Spec 027, gemessen am 16.12.2026): `luns_entfernt` ca. 2 min (zweiter Lauf 109 s, Entfernen 15 s); der erste Lauf brauchte wegen Aussetzern der VM 7 min 32 s.

Dauer nach dem Umzug von VirtualBox auf Hyper-V (gemessen am 16.12.2026, 12 CPUs): `viele_luns` 7 min 20 s, davon ca. 6 min für die 54 Durchgänge von „add drive“ (je 6,1–8,3 s); `leer` ca. 10 s; `build --all` (18 Szenarien) 23 min 4 s, längster Einzelschritt 8,2 s, keine Neustarts.

## Ablage unter `test_data/real/`

| Datei | Inhalt |
|---|---|
| `<szenario>.dhd.xz` | gescrubbtes Abbild (xz) |
| `<szenario>.expected.json` | Sollwerte: `c64` (vom C64) getrennt von `scenario_values` (aus der Szenariodatei) |
| `<szenario>.s<ID><LUN>.xz` | je LUN-Datei: vollständig genullt (xz, wenige KB) |
| `manifest.json` | je Szenario: VICE-Version, Datum, SHA-256 roh und gescrubbt, genullte Bereiche, Abweichungen; bei Laufwerken `lun_files` (Name, Größe, SHA-256 roh und gescrubbt) |

Die Tests entpacken die Abbilder mit der Fixture `real_image` nach `tmp_path` (`tests/conftest.py`, `tests/real_images.py`): stromweise, mit Prüfung der SHA-256 und sparse, LUN-Dateien in denselben Ordner. Sätze mit LUN-Dateien oder ab 256 MiB entpackt die Fixture nur einmal je Testlauf in einen gemeinsamen Ordner; Tests dürfen sie nur lesen und müssen geöffnete Sätze wieder schließen.

## Scrubben

Das Scrubben arbeitet mit einer Erlaubnisliste. Erhalten bleiben nur die Strukturen, die die Anwendung liest: der Konfigurationsblock `$400–$5FF` (mit Laufwerkstabelle und Signatur) und die Sektoren der Partitionstabelle. Alles andere wird genullt.

- **Erzeugte Abbilder**: Genullt wird der Bereich von Dateianfang bis zum Ende der Systempartition, also HD-DOS, die GEOS-Treiber und der Bereich unter dem System. Bei weiteren Signaturen (Spec 026) bleiben auch deren Konfigurationsblock und, soweit lesbar, deren Partitionstabelle erhalten, und genullt wird bis zum Ende des obersten Systems. Ohne gültige Systempartition gilt als Ende X + 144 Blöcke, die Größe, mit der `create sys` sie anlegt. Die von HD-Tools formatierten Partitionen bleiben. LUN-Dateien werden vollständig genullt (die Anwendung liest von ihnen nur Name und Größe); der Vergleich der Auswertung vorher/nachher läuft über den ganzen Satz.
- **Community-Abbilder** (`scrub`): Genullt wird die ganze DHD-Datei außer den Strukturen, die zugehörigen LUN-Dateien vollständig. Dateinamen und -größen bleiben gleich, die Quelle wird nie verändert.

In beiden Fällen bricht das Werkzeug ab, wenn die Anwendung danach etwas anderes auswertet als vorher.

**Lizenzlage**: HD-DOS ist urheberrechtlich geschützt (CMD). Die eingecheckten Abbilder enthalten nur die genannten Strukturen. Die Signatur bei `$5F0` enthält 8 Bytes Maschinencode; sie bleibt als Kennung stehen. Die abschließende rechtliche Bewertung steht als offener Punkt in `docs/OFFENE_PUNKTE.md`.

## Stolpersteine (VICE 3.9)

- **Hänger in HD-Tools**: HD-Tools 1.12 blieb beim Lesen der Tabelle gelegentlich bei „READING PARTITION TABLE“ stehen. Die Ursache ist ein falscher TKSA-Wert in HD-Tools, das Werkzeug patcht ihn beim Start (`patch_hdtools`, siehe `docs/VICE_HAENGER_CMD_HD.md`). Als Absicherung bleibt der Neustart: Erscheint die Auswahl nach „Create“ oder „Delete“ nicht innerhalb von 60 s, startet das Werkzeug VICE neu und führt denselben Schritt noch einmal aus, höchstens fünfmal je Szenario. Bis dahin ist nichts geändert. Die Ausgabe zeigt das als „HD-Tools hängt … VICE wird neu gestartet“.
- **Konfigurationsmodus**: HD-Tools verlangt ihn („HD IS NOT SET FOR RE-CONFIGURATION“). In VICE 3.9 lässt er sich nur über das Menü der Statusleiste einschalten; Tastenkürzel, Kommandozeile und Monitor helfen nicht. Das Werkzeug klickt das Menü per XTest im eigenen Xvfb an. Gelegentlich (ca. 3 von 100) öffnet der Klick auf die Laufwerksanzeige das Menü nicht; das Werkzeug prüft deshalb, ob der Menüeintrag am zweiten Klickpunkt hell ist, und klickt sonst erneut (höchstens dreimal, Meldung „Klick auf die Laufwerksanzeige …-mal wiederholt“). Die Klickpunkte gelten für die feste Fenstergeometrie (800×700 bei 0,0) aus dem eigenen Konfigurationsordner. HD-Tools zeigt sein Hauptmenü auch ohne Konfigurationsmodus; die Meldung kommt erst beim ersten Anlegen. Bricht `build` mit „Konfigurationsmodus nicht angenommen“ ab, zeigen die Bildschirmfotos im Diagnoseordner die richtigen Stellen; dann `[click]` anpassen.
- **Gerät 30**: Im Normalmodus meldet VICE die HD nur auf ihrer Laufwerksnummer (8); eine Abfrage auf Gerät 30 blockiert dann den Bus. Im Konfigurationsmodus sprechen HD-Tools und „add drive“ Gerät 30 an, das funktioniert. Das Werkzeug selbst fragt Gerät 30 nie ab. Ist der Konfigurationsmodus trotzdem nicht gesetzt, endet „add drive“ nach RETURN mit „?DEVICE NOT PRESENT“; das Werkzeug erkennt das sofort (sonst nach 20 s ohne Frage „ADD OR REMOVE DRIVE (A/R)?“), startet VICE neu (höchstens fünfmal je Laufwerk) und legt Bildschirmfotos unter `diag/…/haenger-add-drive-<n>/` ab.
- **Kein Laufwerks-Reset über den Monitor**: Danach antwortet die HD nicht mehr. Deshalb startet jeder Schritt ein frisches VICE.
- **Eigener Konfigurationsordner**: VICE läuft mit `XDG_CONFIG_HOME=<workdir>/vice-config`, ohne `-default`, damit die eigenen VICE-Einstellungen unberührt bleiben. Die `vicerc` braucht den Eintrag `[Version] ConfigVersion=3.9`, sonst erscheint ein Warndialog über dem Fenster. `-hotkeyfile` würde nur ohne `-default` beachtet.
- **Plattengröße**: `create sys` nimmt die Größe aus der Datei. Mit `disk_size` (`-drive8fixedsize` in Bytes) meldet VICE eine größere Platte, so lassen sich Partitionen hinter dem Dateiende anlegen.
- **Aufräumen**: Xvfb und VICE laufen in eigenen Prozessgruppen. Das Werkzeug beendet VICE über den Monitor (`$BB`) und räumt danach nur seine eigenen Prozessgruppen ab, auch nach Fehlern und Strg+C. (`xvfb-run` hinterließ nach einem `kill` laufende Prozesse und wird deshalb nicht verwendet.)
