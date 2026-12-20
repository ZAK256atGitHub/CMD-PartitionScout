# Hänger der CMD-HD-Emulation in VICE 3.9

Sammlung aller Beobachtungen zu einem seltenen Hänger, der beim Anlegen von Partitionen mit HD-Tools in VICE auftritt. Ziel: den Fehler später im Quellcode von VICE suchen und gegebenenfalls dem Autor der CMD-HD-Emulation melden.

Stand: 15.12.2026. Aufgetreten bei der Umsetzung des Testdaten-Generators (Spec 021, `tools/vice_testdata/`).

## Kurzfassung

- **Ursache gefunden (15.12.2026, siehe „Vorgeschichte des Hängers“):** HD-Tools ruft TKSA mit der ungültigen Sekundäradresse `$0F` statt `$6F` auf. Das Boot-ROM der HD quittiert dieses Byte nur etwa 37 µs lang. Verzögert eine Badline des VIC den C64 genau dort, verpasst der KERNAL die Quittung und bricht mit „device not present“ (ST = 3) ab. Die HD wird trotzdem zum Sprecher, und beide Seiten verklemmen sich. Das ist ein Wettlauf in HD-Tools und Boot-ROM, kein Fehler der VICE-Emulation.
- Nach der Wahl von „Create“ (Menüpunkt 4) in HD-Tools zeigt der C64 „READING PARTITION TABLE“. Gelegentlich bleibt es dabei: Das Eingabefeld für die neue Partition erscheint nicht.
- Manchmal geht es nach 25 bis 190 s von selbst weiter, manchmal gar nicht mehr (300 s ohne Fortschritt).
- Häufigkeit: etwa einmal auf 100 Anlegevorgänge, an zufälligen Stellen. Wie voll die Partitionstabelle ist, spielt keine erkennbare Rolle.
- Die Emulation selbst läuft weiter: Der Binary Monitor antwortet, der Bildschirm lässt sich lesen, VICE lässt sich sauber beenden.
- Nach einem Neustart von VICE klappt dieselbe Partition. Das Abbild ist danach byte-identisch mit einem Lauf ohne Hänger.
- Seltenere Monitor-Abfragen und ein Neustart von HD-Tools vor jeder Partition ändern nichts.

## Umgebung

| Bestandteil | Version / Wert |
|---|---|
| VICE | 3.9 (Ubuntu-Paket `vice 3.9+dfsg-1build1`), Binary Monitor meldet 3.9.0.0, API-Version 2 |
| Emulator | `x64sc` |
| Betriebssystem | Ubuntu 26.04.1 LTS, Kernel 7.0.0-48-generic, als Gast in VirtualBox, 8 CPUs, 19 GB RAM |
| Anzeige | eigener Xvfb (`Xvfb :N -screen 0 1024x768x24 -nolisten tcp`), kein Fenstermanager |
| CMD-HD-Boot-ROM | `DRIVES/bootromCMDHD-v2-80.bin`, 32 KB, VICE nutzt die ersten 16 KB (beide Hälften identisch) |
| HD-DOS | V1.92, Laufwerksstatus `73, CMD HD DOS V1.92, 00, 00`, Konfigurationsblock `1.92 03/22/96` |
| HD-Tools | `HD-TOOLS.64` v1.12 von der System-Disk |
| System-Disk | D64 „ZAK256_HDUTILS_HDDOS_V1.92“ (CRC32 907F3178), in Laufwerk 9 (1541) |
| Plattenabbild | genullte Datei, 32 MiB (`volle_tabelle`, `alle_typen`) |

### Aufruf von VICE

```text
x64sc -sounddev dummy -warp \
  -drive8type 4844 -drive8truedrive -drive8fixedsize 0 -8 <abbild>.dhd \
  -binarymonitor -binarymonitoraddress ip4://127.0.0.1:<port> \
  -drive9type 1541 -drive9truedrive -9 <system-disk>.d64
```

Umgebung: `XDG_CONFIG_HOME` zeigt auf einen eigenen Ordner, `DISPLAY` auf den eigenen Xvfb, `WAYLAND_DISPLAY` ist entfernt, `GDK_BACKEND=x11`. Die `vicerc` in diesem Ordner:

```ini
[Version]
ConfigVersion=3.9

[C64SC]
Window0Xpos=0
Window0Ypos=0
Window0Width=800
Window0Height=700
SaveResourcesOnExit=0
ConfirmOnExit=0
SoundDeviceName="dummy"
StartMinimized=0
```

Wichtig: Es lief immer im Warp-Modus und mit `-drive8truedrive`. Ohne Warp wurde nie getestet.

## Ablauf bis zum Hänger

1. **HD-DOS installieren** (eigener VICE-Start): `LOAD"CREATE SYS",9`, `RUN`, RETURN, RETURN (Startblock 384), `Y` („CLEAR AREA BELOW SYSTEM?“), warten auf „PRESS RESET ON HD“, VICE beenden.
2. **Frisches VICE starten** mit dem installierten Abbild.
3. **Konfigurationsmodus einschalten:** In der Statusleiste auf die Laufwerksanzeige „8“ klicken, dann auf „Reset drive #8 to Configuration Mode“ (per XTest im Xvfb). Tastenkürzel, Kommandozeile und Monitor bieten diese Aktion in VICE 3.9 nicht.
4. **HD-Tools starten:** `LOAD"HD-TOOLS.64",9`, `RUN`, Leertaste, Hauptmenü „PRESS A KEY (1-6) FOR SELECTION“.
5. **Je Partition:**
   1. `4` tippen. HD-Tools zeigt „CREATE NEW PARTITION“ und „READING PARTITION TABLE“. **Hier tritt der Hänger auf.**
   2. Normalerweise erscheint nach ca. 0,5 s die Eingabezeile, z. B. `.001.NAME....00256.NATV.`.
   3. Nummer, Typ, Größe und Namen mit `+`/`-`, RETURN und Text eingeben.
   4. „WRITE NEW TABLE TO HD (Y/N)?“ mit `Y`, „PRESS ANY KEY TO CONTINUE“ mit Leertaste, zurück im Hauptmenü.
6. Am Ende Menüpunkt 6, Leertaste, READY, VICE per Monitor-Befehl `$BB` beenden.

Alle Partitionen eines Laufs entstehen in einer einzigen VICE-Sitzung. Bei `volle_tabelle` sind das 254 Native-Partitionen mit je 256 Blöcken (Nummern 1–254, Namen `P001`–`P254`), angelegt in aufsteigender Reihenfolge.

### Bildschirm beim Hänger

Immer derselbe Inhalt, der Rest des Bildschirms ist leer:

```text
          CREATE NEW PARTITION

        READING PARTITION TABLE
```

Bildschirmfotos (`fehler.png`) und die VICE-Logs liegen in den Diagnoseordnern (siehe unten).

## Beobachtete Läufe

Abfrageintervall bedeutet: So oft hielt das Werkzeug die Emulation über den Binary Monitor an, um den Bildschirmspeicher `$0400–$07E7` zu lesen (Befehl `$01`, danach `$AA` zum Fortsetzen).

| Nr. | Start | Szenario | Abfrageintervall | Besonderheit | Ergebnis |
|---|---|---|---|---|---|
| 1 | 15:31:50 | volle_tabelle | 0,1 s | – | durchgelaufen, längste Partition 2,2 s |
| 2 | 15:39:45 | volle_tabelle | 0,1 s | VM fror um 15:44–15:53 mehrmals ein | lange Pausen bei P16 (186,6 s), P18 (137,6 s), P29 (186,2 s); Abbruch bei P90 nach 60 s |
| 3 | 15:59:59 | volle_tabelle | 0,1 s | – | Pause bei P94 (54,1 s); Abbruch bei P113 nach 60 s |
| 4 | 16:06:03 | volle_tabelle | 0,1 s | Wartezeit 300 s | Hänger bei P87, 300 s ohne Fortschritt |
| 5 | 16:21:26 | volle_tabelle | 0,5 s | – | Hänger bei P7, 300 s ohne Fortschritt |
| 6 | 16:27:07 | volle_tabelle | 0,5 s | – | Hänger bei P73, 300 s ohne Fortschritt |
| 7 | 16:40:02 | alle_typen | 0,1 s | HD-Tools vor jeder Partition beendet und neu geladen | Hänger bei der 6. Partition (Nr. 4, Typ PBUF), 300 s ohne Fortschritt |
| 8 | 16:49:22 | volle_tabelle | 0,1 s | VICE-Neustart nach 60 s Hänger | Hänger bei P62, P73, P189, jeweils nach Neustart weiter; Pausen bei P172 (60,5 s), P211 (25,5 s), P225 (57,0 s), P231 (7,8 s); Abbild byte-identisch mit Lauf 1 |

Dazu kamen am selben Tag gut zehn Läufe der kleinen Szenarien (`leer`, `alle_typen`, `hinter_dateiende` mit 0 bis 7 Partitionen) ohne Hänger, außer Lauf 7.

Ungefähre Rate: rund 950 Anlegevorgänge, davon 9 Hänger ohne Fortschritt (Läufe 2–7 und dreimal in Lauf 8), dazu etwa 8 lange Pausen mit späterem Fortschritt.

### Was die langen Pausen betrifft

Bei den Pausen (25–190 s, danach geht es weiter) ist nicht genau festgehalten, in welchem Schritt sie auftraten. Das Werkzeug misst nur die Gesamtzeit je Partition. In Lauf 2 lag die Wartezeit für das Eingabefeld bei 60 s; Pausen von 137–186 s können dort also nicht allein beim Lesen der Tabelle entstanden sein. Pausen gibt es damit möglicherweise auch beim Schreiben der Tabelle oder beim Rücksprung ins Menü. Ob Pause und Hänger dieselbe Ursache haben, ist offen.

## Durchgeführte Versuche

| Versuch | Ergebnis | Schluss |
|---|---|---|
| Abfrageintervall 0,5 s statt 0,1 s (Läufe 5, 6) | Hänger bei P7 und P73 | Das häufige Anhalten der Emulation über den Monitor ist als Ursache unwahrscheinlich |
| HD-Tools vor jeder Partition über Menüpunkt 6 beenden und neu laden (Lauf 7) | Hänger nach 5 Partitionen; der Konfigurationsmodus bleibt dabei erhalten | Der Zustand von HD-Tools ist nicht die Ursache |
| VICE nach 60 s Hänger beenden und neu starten (Lauf 8) | Dieselbe Partition klappt danach; das Ergebnis ist byte-identisch | Beim Hänger ist noch nichts geschrieben; ein frisches VICE arbeitet zuverlässig |
| Laufwerks-Reset über den Monitor (`$CC` mit Gerät 8), aus einem früheren Vorversuch | Die HD bootet nicht neu und antwortet danach nicht mehr | Kein Ersatz für den VICE-Neustart |

Die VirtualBox-VM ist am selben Nachmittag mehrmals eingefroren (Watchdog-Timeout von `systemd-oomd`, RCU-Stall, Neustart der Desktop-Sitzung). Das betrifft aber nur Lauf 2 und um 15:58 die Zeit vor Lauf 3. Während der Läufe 4 bis 8 meldet das Systemprotokoll kein Einfrieren. Der Hänger tritt also auch ohne Störung von außen auf.

## Betrieb ohne Warp (15.12.2026, ab 17:12)

Ein Versuch, `volle_tabelle` ohne `-warp` zu erzeugen, scheiterte schon an Vorfragen. Getestet wurde mit `alle_typen` (7 Partitionen), Schalter `CMDPS_VICE_WARP=0`, alle Wartezeiten verzehnfacht (`CMDPS_VICE_TIMEOUT_FACTOR=10`).

| Schritt | mit Warp | ohne Warp |
|---|---|---|
| HD-DOS installieren (`create sys`) | ca. 10 s | ca. 187 s |
| Partition anlegen, davon Tabelle lesen | ca. 1,5 s, davon 1,1 s | ca. 25–27 s, davon ca. 20 s |

Auffälligkeiten ohne Warp:

1. **Gebündelte Tasten gehen verloren.** Mehrere `+` auf einmal in den Tastaturpuffer: Einzelne kommen nicht an. Abhilfe im Werkzeug: jede Taste einzeln, Warten auf die Änderung am Bildschirm.
2. **Blättern im Nummernfeld verhält sich anders.** Mit Warp überspringt `+` bereits belegte Nummern (aus 2 wird nach fünfmal `+` die 8, wenn 3 belegt ist). Ohne Warp landete dieselbe Zahl einzeln geprüfter Tastendrücke eine Nummer zu niedrig (6 statt 7). Das Verhalten der Tasteneingabe hängt also von der Emulationsgeschwindigkeit ab. Abhilfe im Werkzeug: drücken, bis der Bildschirm den Zielwert zeigt.
3. **Neue Partitionen erreichen die Abbilddatei nicht.** HD-Tools meldet jede Partition als geschrieben, und innerhalb derselben VICE-Sitzung kennt die HD sie auch (HD-Tools berücksichtigt sie beim nächsten Anlegen). Nach dem Beenden von VICE (Monitor-Befehl `$BB`) enthält die Datei aber nur die Systempartition, und nach einem Neustart zeigt `$=P` nur `SYSTEM`. Auch 20 s Warten nach dem Verlassen von HD-Tools änderte nichts (zwei Läufe). Mit Warp werden dieselben Schritte zuverlässig gespeichert. Offen ist, ob HD-DOS die Tabelle erst bei einem bestimmten Ereignis (etwa einem Reset der HD, den HD-Tools beim Beenden verlangt) schreibt oder ob VICE Schreibzugriffe auf das Abbild zwischenspeichert und beim Beenden ohne Warp verliert.
   - **Reset der HD vor dem Beenden** (Lauf 17:49): Nach dem Verlassen von HD-Tools 20 s warten, im Menü der Laufwerksanzeige „Reset drive #8“ anklicken (Bildschirmfotos bestätigen den Klick), weitere 20 s warten, dann VICE beenden. Ergebnis unverändert: Die Datei enthält nur die Systempartition.
   - **Abbild trennen vor dem Beenden** (Lauf 18:05): Nach dem Verlassen von HD-Tools 20 s warten, im Menü der Laufwerksanzeige „Detach disk from drive #8…“ anklicken (es öffnet sich kein Dialog), 5 s warten, VICE beenden. Ergebnis unverändert. Da VICE beim Trennen zwischengespeicherte Schreibzugriffe in die Datei schreiben müsste, hat die emulierte HD die neue Tabelle offenbar nie auf ihre Platte geschrieben, sondern nur im eigenen Speicher gehalten.
   - **Nicht alle Schreibzugriffe fehlen.** Die Installation mit `create sys` lief ebenfalls ohne Warp, und ihr Ergebnis (Systempartition, HD-DOS) steht in der Datei. Verloren gehen also nur die Schreibzugriffe von HD-Tools im Konfigurationsmodus.
   - Im selben Lauf lieferte das anschließende Abfragen des Laufwerksstatus in einem frischen VICE eine Zeile mit nur drei statt vier Teilen. Ein späteres Abfragen an derselben Datei ergab wieder normal `73, CMD HD DOS V1.92, 00, 00`; der Wortlaut der abweichenden Zeile ist nicht festgehalten.
4. **Lange Pause auch ohne Warp.** In einem Lauf brauchte eine Partition 364 s statt ca. 25 s. Wo genau die Zeit verging, ist nicht erfasst; die Messung der Phasen kam erst danach dazu. In den beiden folgenden Läufen (14 Partitionen) trat keine Pause auf, alle Phasen lagen gleichmäßig bei ca. 20 s Lesen.

Für die Untersuchung im Quellcode ist Punkt 3 vermutlich der wichtigste Hinweis: Er zeigt, dass Schreibzugriffe der CMD-HD-Emulation auf die Datei vom Zeitverhalten abhängen. Das passt zur Vermutung, dass Teile der Emulation mit der echten Uhrzeit statt mit emulierten Takten rechnen.

Das Werkzeug bricht seit diesem Versuch ab, wenn Partitionen in `$=P` oder im Abbild fehlen. Vorher hat es nur gewarnt und im dritten Lauf ein leeres `alle_typen` abgelegt; die eingecheckte Fassung wurde aus Git wiederhergestellt.

## Vermutungen

Stand nach der Durchsicht des Quellcodes (siehe „Befunde aus dem Quellcode“):

1. **Handshake-Verklemmung zwischen C64 und HD.** HD-Tools liest die Tabelle über den seriellen Bus. C64 und HD warten jeweils auf ein Signal der anderen Seite. Bei langen Pausen mit Fortsetzung könnte eine Zeitüberschreitung mit neuem Versuch in HD-Tools oder HD-DOS greifen. *Bestätigt durch den Snapshot vom 15.12.2026 (siehe „Zustand beim Hänger“):* C64 und HD warten gegenseitig auf die Freigabe von CLK bzw. DATA. Die Emulation läuft taktgenau und vorhersagbar. Zufällig ist nur, in welchem Takt eine Taste ankommt. Ein Hänger bei etwa 1 % der Vorgänge passt zu einem Wettlauf, der nur bei bestimmten Takten zwischen C64 und HD auftritt.
2. **Fehler in der CMD-HD-Emulation von VICE**, z. B. bei der SCSI-Emulation, der VIA- oder Interrupt-Steuerung oder der Zeitberechnung der Festplattenzugriffe. Möglich ist auch ein Teil, der nach echter Uhrzeit statt nach emulierten Takten rechnet und im Warp-Modus aus dem Tritt kommt. *Weitgehend widerlegt für SCSI und Echtzeit:* Die SCSI-Emulation hat kein Zeitmodell, und die einzige Echtzeitquelle (die Uhr RTC 72421) wird beim Lesen der Tabelle nicht benutzt. Offen bleibt der serielle Bus (VIA, schnelle Übertragung).
3. **Nur im Konfigurationsmodus.** Beobachtet wurde der Hänger nur in HD-Tools, also nur im Konfigurationsmodus. Das Laden von `$=P` im normalen Betrieb hing nie, kam aber nur etwa 15-mal vor. *Ungeprüft.*

## Befunde aus dem Quellcode (VICE 3.9)

Gelesen am 15.12.2026 im Quelltarball `vice-3.9.tar.gz` von SourceForge. Verglichen wurde mit dem Trunk über den GitHub-Spiegel `VICE-Team/svn-mirror`. Dateipfade sind relativ zu `vice-3.9/src/`.

### Dateien und Autor

| Datei | Inhalt |
|---|---|
| `drive/iec/cmdhd.c` | gesamte CMD-HD-Hardware: VIA U9 (SCSI) und U10 (serieller Bus), 8255 U11 (Parallelbus, Tasten, SCSI-Steuerleitungen), RTC, Speicheraufteilung, Reset, Tasten |
| `core/scsi.c` | SCSI-Zielgerät, liest und schreibt das Abbild |
| `core/rtc/rtc-72421.c`, `core/rtc/rtc.c` | Echtzeituhr RTC 72421 |
| `drive/iec/memiec.c` | Speicherbelegung des Laufwerks (CMD HD ab Zeile 226) |

Autor von `cmdhd.c` und `scsi.c`: Roberto Muscedere (steht im Dateikopf).

### Zeitmodell: keine Echtzeit im SCSI-Pfad

- **SCSI ist rein synchron.** Jedes Byte wird beim Zugriff des Laufwerks-Prozessors auf Port A der VIA U9 übergeben (`read_pra9`/`store_pra9` in `cmdhd.c:794–821` → `scsi_process_ack` in `scsi.c:346`). Es gibt keine Alarme, keine Wartezeiten und keine Uhrzeit. Ein READ liest sofort mit `fseeko` und `fread` (`scsi_image_read`, `scsi.c:161`).
- **Schreibzugriffe gehen sofort in die Datei.** `scsi_image_write` (`scsi.c:204`) schreibt jeden 512-Byte-Block mit `fwrite` und ruft gleich danach `fflush` auf. VICE puffert also nichts, was beim Beenden verloren gehen könnte.
- **Die einzige Echtzeitquelle ist die RTC.** `rtc_get_latch` (`core/rtc/rtc.c:192`) liefert `time(NULL) + offset`. Jede Abfrage eines Uhrregisters (`rtc72421_read`, `rtc-72421.c:130`) liest also die Uhr des Rechners. Das Register CTRL0 (HOLD/BUSY) wird gespeichert, aber nicht ausgewertet.
- **Der Laufwerks-Prozessor läuft taktgenau mit dem C64.** Laufwerkstakt 2 MHz (`drivesync.c:101`), Zeitgeber und Alarme zählen in Takten. Abgesehen von der RTC hängt der Zustand der HD nur von den Eingaben ab und davon, in welchem Takt sie eintreffen.

### Wo die RTC benutzt wird

Gesucht wurde nach absoluten Zugriffen auf `$8C00–$8DFF` (dort liegt die RTC, `cmdhd.c:606` und `694`), mit einem kleinen 65C02-Disassembler:

- **Boot-ROM 2.80, `$D0DB–$D104`:** Die Schleife liest die Einerstelle der Sekunden (`$8C00`) und die Tasten (`$8801`). Solange eine Taste gedrückt ist, wartet sie bis zu 5 Sekunden nach RTC, also nach echter Zeit. Das betrifft nur die Tasten direkt nach einem Reset.
- **HD-DOS 1.92 (Datei `hdos v1.92`, Ladeadresse `$2000`, Dateiversatz `$3FCF–$402B` und `$40C5–$41AB`):** Hier wird die Uhrzeit nur als Text ausgegeben bzw. gestellt. Eine Wartezeit nach RTC kommt nicht vor.
- **HD-Tools 1.12:** kein Zugriff auf die RTC.

Indirekte Zugriffe (über Zeiger) findet diese Suche nicht. Eine Wartezeit nach echter Zeit beim Lesen der Partitionstabelle ist damit unwahrscheinlich, aber nicht ganz ausgeschlossen.

### Folgen für die Beobachtungen

- **Hänger:** Die Emulation ist taktgenau und vorhersagbar. Zufällig ist im Ablauf nur, in welchem Takt eine Taste über den Monitor ankommt und wann der Monitor anhält. Davon hängt ab, in welcher Lage sich das Laufwerk befindet, wenn HD-Tools „Create“ startet. Ein Hänger bei etwa 1 % passt zu einem Wettlauf im Protokoll des seriellen Busses: entweder in der Emulation (`store_prb10`/`read_prb10`, schnelle Übertragung über `store_sr10` und `iec_fast_drive_direction`, `cmdhd.c:879–979`) oder in HD-Tools/HD-DOS selbst. Die SCSI-Seite kommt als Ursache kaum in Frage: Sie hängt nur von den Zugriffen des Laufwerks-Prozessors ab.
- **Lange Pausen mit Fortsetzung:** Eine vorhersagbare Emulation kommt aus einer echten Verklemmung nicht von selbst heraus. Wenn es nach 25–190 s weitergeht, muss sich also etwas von außen geändert haben. Die RTC wäre die einzige solche Quelle im Laufwerk, wird aber auf dem bekannten Pfad nicht benutzt. Möglich ist auch, dass die Pausen gar nicht beim Lesen der Tabelle entstehen (siehe „Was die langen Pausen betrifft“) oder dass das Anhalten über den Monitor den Ablauf verschiebt. Das ist offen.
- **Ohne Warp fehlen Schreibzugriffe:** Da `scsi_image_write` jeden Block sofort schreibt und `fflush` aufruft, hat die emulierte HD in diesen Läufen kein SCSI-WRITE für die Partitionstabelle abgesetzt. Das bestätigt den Schluss aus dem Versuch „Abbild trennen vor dem Beenden“. Die Ursache liegt im Ablauf von HD-Tools/HD-DOS bei echter Geschwindigkeit (etwa verlorene oder anders gedeutete Tastendrücke, siehe Punkte 1 und 2 dort), nicht in einem Puffer von VICE.

### Nebenbefunde

- **Rangfolgefehler bei den Tasten** (`cmdhd_reset`, `cmdhd.c:1265–1266`): `c = *(clk_ptr) + cmdhd_has_sig(...) ? 8000000 : 500000;` wird gelesen als `(clk + sig) ? 8000000 : 500000`. Da der Laufwerkstakt beim Reset auf 6 steht (`drivecpu65c02.c:158`), ergibt das immer 8 000 000 Takte, also etwa 4 s emulierte Zeit. Gemeint waren 500 000 Takte bei einem Warmstart. Für den Hänger spielt das keine Rolle, für eine Meldung an VICE ist es aber nützlich. Nebenbei: Das Boot-ROM misst sein Tastenfenster nach RTC (echte Zeit), VICE lässt die Taste nach emulierten Takten los. Im Warp-Modus passen diese beiden Zeiten nicht zusammen.
- **Monitorzugriffe auf den Laufwerksspeicher haben Nebenwirkungen.** Für `$4000–$FFFF` setzt `memiec.c:232` keine eigene Peek-Funktion. `drivemem_set_func` nimmt dann die Lesefunktion `cmdhd_read` (`drivemem.c:153–155`). Liest der Monitor `$8400/$8401` (VIA U9), schiebt das den SCSI-Handshake weiter (`scsi_process_ack`). Lesen in `$8000–$8FFF` ändert außerdem die Interrupt-Flags der VIAs. Beim Festhalten des Zustands darf dieser Bereich also nicht über den Monitor gelesen werden. `cmdhd_peek` (`cmdhd.c:725`) gibt immer 0 zurück, ist aber nirgends angeschlossen. Warum Speicherbereich 1 im Vorversuch nur Nullen lieferte, ist damit noch nicht erklärt.
- **Änderungen im Trunk nach 3.9:** In `cmdhd.c` gab es drei Änderungen: am 01.05.2026 nur Kommentare, am 15.06.2026 „Side-effect free looking at VIA I/O ports“ (`read_pra9`/`read_prb9` mit `peek_only`, betrifft nur Monitorzugriffe) und am 06.12.2026 die Korrektur einer undefinierten Linksverschiebung in `get_pb` (bei üblichen Compilern ändert sich das Verhalten nicht). `scsi.c` blieb unverändert. Eine neuere Version behebt den Hänger also vermutlich nicht.

## Zustand beim Hänger (Snapshot, 15.12.2026, 18:45)

Diagnoselauf mit `hangsnap.py`, einer Nachbildung von `build volle_tabelle` ohne Neustart. Das Skript hält beim Hänger fest: Register von C64 und Laufwerk sechsmal im Abstand von 2 s, Snapshot `snap-1.vsf` sofort und `snap-2.vsf` 22 s später (ROMs ja, Disks nein), dazu ein Bildschirmfoto. Der Hänger kam beim 199. Anlegevorgang (Partition 199). Vorher gab es lange Pausen bei P060 (72,4 s), P192 (148,7 s) und P196 (106,9 s). Bei P192 und P196 griff die 60-s-Grenze für das Lesen nicht. Dort verging die Zeit also mindestens zum Teil bei der Eingabe oder beim Schreiben.

Ordner: `~/.local/share/cmd-partitionscout/vice_testdata/diag/20261215-183235-hangsnap/`. Er enthält auch die Skripte `hangsnap.py` (Lauf), `vsf.py` (Snapshot zerlegen) und `dis65c02.py` (Disassembler).

### Befund: Verklemmung auf dem seriellen Bus

Beide Snapshots zeigen denselben Zustand. Beide Prozessoren laufen, kreisen aber in Warteschleifen ohne Zeitgrenze:

| | C64 (HD-Tools, KERNAL) | CMD HD (Boot-ROM 2.80, Konfigurationsmodus) |
|---|---|---|
| Programmzähler | `$EE1B–$EE1E` / `$EEA9–$EEB1`: ACPTR, Warteschleife am Anfang | `$C73D–$C747`: Warteschleife, aufgerufen von `$C9FE` |
| hält selbst | DATA auf low (CIA 2 `$DD00` = `$27`, Bit 5) | CLK auf low (VIA U10 PRB = `$19`, Bit 3) |
| wartet auf | CLK high (Sprecher bereit) | DATA high (Hörer bereit) |
| Zeitgrenze | keine (KERNAL `$EE1B`) | keine; nur ATN bricht ab (`$C744`) |

Jede Seite wartet darauf, dass die andere ihre Leitung freigibt. Das erklärt den Hänger ohne Fortschritt.

Die SCSI-Seite ist unauffällig: Bus frei, letzter Befehl READ(10) für LBA `$210` mit 1 Block, vollständig abgeschlossen (Modul `CMDHD0SCSI`).

### Wie es dazu kommt

- **C64:** HD-Tools liest den Speicher der HD mit `M-R` in Seiten zu 256 Byte (Routine `$5030`): LISTEN 30, `M-R`, Adresse `$5000`, Anzahl `$FF`, UNLISTEN, TALK 30, TKSA 15. Danach folgen 256-mal ACPTR ohne Prüfung von ST (`$5047–$504F`). Beim Hänger ist Y = 0: Der C64 steckt im **ersten** ACPTR der Seite und hält DATA seit TKSA auf low. Nebenbei: HD-Tools verlangt 255 Bytes (`$FF`), liest aber 256. Das 256. Byte endet regulär mit einer Zeitüberschreitung (ST = `$03` im Snapshot).
- **HD:** Die Senderoutine `$C9CE` gibt CLK frei (`$C9D3–$C9D8`) und prüft dabei den Zustand von DATA:
  - DATA low (Hörer noch nicht bereit, Normalfall): weiter bei `$C9DE`, auf DATA high warten, dann senden.
  - DATA schon high: weiter bei `$C9E8`, auf DATA low warten (EOI-Quittung), dann bei `$C9FB` CLK wieder auf low ziehen und auf DATA high warten (`$C9FE` → `$C73D`).
  
  Der Stapel des Laufwerks (Rücksprung `$C9EE`) zeigt den **zweiten** Weg. Das Byte war aber kein letztes Byte (Kanalflag `$35F1` = `$88`, Bit 3 gesetzt). Die HD hat beim Freigeben von CLK also DATA high gelesen.
- **Folge:** CLK ist nur kurz high, etwa 69 Takte bei 2 MHz, also rund 35 µs (`$C9D8` bis `$C775`). Ein Durchlauf der C64-Schleife bei `$EE1B` dauert etwa 27 µs, mit Badline des VIC bis etwa 67 µs. Verpasst der C64 dieses kurze High, wartet er weiter auf CLK high. Die HD wartet dann bei `$C9FE` auf DATA high. Keiner kommt mehr weiter.

Offen ist, warum die HD bei `$C9D3` DATA high sieht, obwohl der C64 DATA seit TKSA auf low hält. Nach dem KERNAL-Ablauf (`$EDCD` DATA low vor ATN high bei `$EDD0`) dürfte das nicht vorkommen. Möglich sind ein Fehler bei der Übernahme der Leitungen zwischen C64 und Laufwerk in VICE (`iecbus`, Abgleich der Prozessoren) oder ein kurzes Freigeben von CLK durch die HD vor `$C9CE`. Im zweiten Fall sähe der C64 CLK high, gäbe DATA frei und bekäme danach eine Zeitüberschreitung. Dafür müsste man die Vorgeschichte aufzeichnen: einen Snapshot vor dem Hänger, z. B. vor jedem „4“, und dann Schritt für Schritt im Monitor bis zum Hänger. Oder die IEC-Leitungen mit `CMDBUS`/`DEBUG` in einem selbst gebauten VICE protokollieren.

### Folgen für die Umgehung

Ein Abbruch über ATN würde die HD befreien (`$C744` springt bei ATN nach `$C623`). Der C64 hängt aber im KERNAL ohne Zeitgrenze. Von außen ginge das nur mit einem Eingriff über den Monitor, und der wäre unsauberer als der bisherige Neustart von VICE. Die Umgehung bleibt deshalb so, wie sie ist.

## Vorgeschichte des Hängers (Aufzeichnung, 15.12.2026)

Zwei Läufe mit `hangtrace.py`, einer Nachbildung von `build volle_tabelle`. Ein Haltepunkt im Laufwerk bei `$C9E8` mit der Bedingung `A != $00` fängt den seltenen Zweig der Senderoutine ab. Bei jedem Treffer hält das Skript einen Snapshot und die CPU-History fest: `chis 60000` über `-remotemonitor`, VICE mit `-monchislines 200000`, C64 und HD getrennt und gemischt. In beiden Läufen trat der Zweig genau einmal auf, und jedes Mal folgte der Hänger: Lauf 1 bei Partition 19, Lauf 2 bei Partition 9.

Ordner:
- `~/.local/share/cmd-partitionscout/vice_testdata/diag/20261215-hangtrace-trace1/`: nur die History der HD
- `~/.local/share/cmd-partitionscout/vice_testdata/diag/20261215-hangtrace-trace2/`: `chis-beide.txt`, `chis-c64.txt`, `chis-hd.txt`, dazu die Skripte

### Ablauf (Lauf 2, Fall `fall-01-P009`)

HD-Tools liest eine Seite mit `M-R` (Routine `$5030`, siehe „Zustand beim Hänger“). Für das Lesen ruft es `TALK 30` und danach **`TKSA` mit `A = $0F`** auf (`$5042 LDA #$0F`, `$5044 JSR $FF96`). Der KERNAL schickt den Wert unverändert unter ATN. Richtig wäre `$6F` (`$60` + Sekundäradresse 15). HD-Tools hat das an keiner weiteren Stelle.

1. **HD empfängt `$0F`** (`$C5C1`, A = `$0F`). Das ist weder TALK/LISTEN noch UNTALK/UNLISTEN noch eine gültige Sekundäradresse (`AND #$60` ≠ `$60`, `$C603–$C607`). Weiter bei `$C65D`: Bit 6 von `$3603` ist 0 (`BVC $C669`). Also gibt die HD alle Leitungen frei (`$C669 LDA #$00`, `$C66B STA $8000`) und wartet bei `$C66E` auf das Ende von ATN.
2. **Die Quittung ist nur kurz.** Nach dem letzten Bit zieht die HD DATA auf low (`$C707 JSR $C763`, `$C768 STA $8000` mit `$86`). Schon 75 Laufwerkstakte später, also etwa 37 µs, gibt sie DATA bei `$C66B` wieder frei.
3. **Der C64 verpasst die Quittung.** Nach dem letzten Bit (`$ED8B`) braucht `DEC $A5 / BNE` hier 48 statt 5 Takte: eine Badline des VIC. Die erste Abfrage von DATA (`$EEAC`) kommt deshalb erst 88 µs nach dem letzten Bit. Da ist DATA wieder high. Alle Abfragen der folgenden 1 ms lesen `$9F` (DATA high), dann folgt die Zeitüberschreitung: `$EDB0 LDA #$03`, `JSR $FE1C`, also ST = 3 („device not present“).
4. **Fehlerweg des KERNAL:** ATN frei (`$EDC3`), kurze Pause, CLK und DATA frei (`$EE8A`, `$EE9C`). Danach macht TKSA einfach weiter: DATA low (`$EDCD`), ATN frei, CLK frei, Warten auf CLK low.
5. **Die HD ist schon weiter.** Sie ist durch das vorige `TALK 30` als Sprecher adressiert (`$3676`). Mit dem Ende von ATN wechselt sie in die Senderrolle: DATA frei, CLK low (`$C648–$C64B`), Pause, dann die Senderoutine. Bei `$C9D3` liest sie DATA high (`$1C`), weil der C64 auf seinem Fehlerweg DATA kurz freigegeben hat. Sie nimmt deshalb den Zweig `$C9E8`, wartet auf DATA low (das kommt mit `$EDCD`), zieht CLK auf low und wartet auf DATA high.
6. **Verklemmung:** Der C64 kehrt aus TKSA zurück und wartet in ACPTR bei `$EE1B` auf CLK high, während er selbst DATA hält. Die HD wartet bei `$C9FE` auf DATA high, während sie selbst CLK hält. Keine der beiden Seiten hat hier eine Zeitgrenze.

Normalerweise erwischt der C64 die 37-µs-Quittung: Ohne Badline kommt seine erste Abfrage etwa 47 Takte nach dem letzten Bit. Es gibt dann keinen Fehler, und die Übergabe läuft regulär. Damit erklärt sich die Häufigkeit von etwa 1 %. Der Hänger hängt davon ab, wo im Bildaufbau der VIC gerade steht, wenn das letzte Bit gesendet wird. Lauf 1 (`fall-01-P019`) zeigt auf Seite der HD dasselbe Bild: `$0F` empfangen, `$C669/$C66B`, DATA nach 75 Takten wieder frei.

### Herkunft der Routine in HD-Tools

`hd-tools.64` von der System-Disk (`ZAK256_HDUTILS_HDDOS_V1.92_CRC32_907F3178.d64`) ist ein BASIC-Programm, das mit Petspeed kompiliert wurde. Es beginnt mit `SYS (2073) PETSPEED` und lädt nach `$0801–$480F`. Die Routine bei `$5000–$5076` gehört also nicht zum kompilierten Code. Sie steht als **DATA-Liste mit 119 Zahlen** im Programm (ab Offset 8638 der Datei, Adresse `$29BD`). Petspeed legt jeden Wert als Längenbuchstaben, Dezimaltext und Bytewert ab, z. B. `B76` + `$4C`. Die entschlüsselten Werte stimmen Byte für Byte mit dem Speicher `$5000–$5076` im Snapshot überein. Das BASIC-Programm schreibt sie also per POKE dorthin und ruft sie mit SYS auf.

Aufbau der Routine:

```
$5000  JMP $5006               ; Befehl an Kanal 15 senden (SETNAM/SETLFS/OPEN …)
$5003  JMP $5030               ; eine Seite HD-Speicher lesen
$502D  "M-R"
$5030  LDA #$1E / JSR LISTEN   ; Gerät 30
       LDA #$6F / JSR $5057    ; SECOND $6F (richtig), dann "M-R", Adresse $FD/$FE, Anzahl $FF
       JSR UNLSN
       LDA #$1E / JSR TALK
       LDA #$0F / JSR TKSA     ; Fehler: müsste $6F sein
       LDY #0
  loop JSR ACPTR / STA ($FB),Y / INY / BNE loop   ; 256 Bytes
       JSR UNTALK / INC $FC / RTS
```

Der Fehler steht also im BASIC-Quelltext von HD-Tools 1.12, nicht in Petspeed und nicht in VICE: Beim `LISTEN` steht korrekt `$6F`, beim `TALK` der 68. Wert der DATA-Liste `15` statt `111`. Wahrscheinlich wurde die Kanalnummer statt der Sekundäradresse eingetragen. Aus derselben Liste stammt der harmlose Nebenfehler: Anzahl `255`, die Schleife liest aber 256 Bytes.

Die Datei selbst lässt sich nicht einfach berichtigen: Aus `B15` + Byte würde `C111` + Byte, ein Zeichen länger, und alle folgenden Adressen im kompilierten Programm würden sich verschieben. Der Generator setzt deshalb das Byte `$5043` im Speicher, nachdem die Routine dort steht.

Alle Texte und die vollständige DATA-Liste stehen im Anhang „Texte und DATA-Liste aus `hd-tools.64`“.

### Versionen und Quelltext von HD-Tools (Recherche 15.12.2026)

- **Neuere Version:** Keine gefunden. HD-Tools 1.12 auf der HD-Utilities-Disk mit HD-DOS 1.92 gilt als letzte bekannte Fassung (u. a. [Mike Naberezny – CMD HD Series](https://mikenaberezny.com/hardware/c64-128/cmd-hd-series/)). Nach 1.13, 1.14 oder 1.20 wurde gezielt gesucht, ohne Treffer. Von der Utilities-Disk sind mehrere D64-Fassungen im Umlauf (commodore.software, cbm8bit.com, commodoreserver.com); deren `hd-tools.64` wurde nicht verglichen. Eine abweichende Fassung erkennt `patch_hdtools` an den Bytes bei `$5042` und bricht ab.
- **Autoren:** Die Texte im Programm nennen `HD-TOOLS V1.12` und `D.COTTON M.FELLOWS` (Doug Cotton, Mark Fellows von CMD).
- **Kein BASIC-Quelltext:** Eine unkompilierte Fassung ist nicht bekannt, weder im Netz noch auf der Disk. Der Zwischencode ließ sich aber zurückübersetzen (siehe nächster Abschnitt). `hd-tools.128` ist ebenfalls kompiliert bzw. Maschinencode (`1990 SYS18496:(C)1990 CMD`). Das Handbuch von PetSpeed 64 verlangt, Maschinenroutinen vor dem Kompilieren zu entfernen ([PetSpeed 64 manual](https://6502.org/users/mycorner/6502/petspeed/index.html)). Das erklärt, warum die Leseroutine als DATA-Liste im Programm steht.
- **Andere Programme der Disk sind reines BASIC** und mit `petcat` lesbar: `partition info` (`REM PARTITION INFO V1.01 06/25/91`), `drive info`, `fix blocks` (`REM FIX BLOCKS (C)1990 CMD`), `set hd clock` (`REM … BY DOUG COTTON (C) 1990`), `subpartition aid`. Sie lesen den Speicher der HD mit `M-R` über `OPEN15,DV,15` bzw. `PRINT#15`. Dabei bildet der KERNAL die Sekundäradresse `$6F` selbst. Nur HD-Tools ruft `TALK`/`TKSA` direkt auf und hat dabei den Fehler.

### Petspeed-Zwischencode entschlüsselt (15.12.2026)

Der Zwischencode von `hd-tools.64` ist entschlüsselt. Das Ergebnis ist ein BASIC-ähnliches Listing des ganzen Programms, rund 700 Zeilen. Es liegt nicht im Repo, weil die Rechte an HD-Tools bei CMD liegen, sondern nur lokal unter `~/.local/share/cmd-partitionscout/hd-tools/hd-tools-decompiliert.txt`. Mit dem Decompiler lässt es sich aus `hd-tools.64` neu erzeugen. Den Original-Quelltext liefert es nicht: Zeilennummern und Variablennamen fehlen, die Variablen heißen nach ihrer Adresse (`V2800$`), Sprungziele nach der Adresse im Zwischencode (`L2FB6`). Der Decompiler liegt unter `tools/petspeed_decompiler/`. Dessen README beschreibt alle Opcodes.

**Aufbau des Zwischencodes:**

- **Kopf:** `10 SYS (2073) PETSPEED`, bei `$0819` ein Sprung in das Laufzeitsystem. `$081C/$081D` zeigt auf die DATA-Liste (`$29BD`), `$0822/$0823` auf den Zwischencode (Beginn `$2CBC`, Ende `$480F`). Ab `$0826` steht eine Sprungtabelle mit 128 Einträgen.
- **Interpreter:** Er steht bei `$0926`. Der Befehlszeiger liegt in `$39/$3A`. Gerechnet wird mit zwei Registern, FAC (`$61–$66`) und ARG (`$69–$6E`), dazu mit dem Prozessorstapel. Die Arithmetik übernehmen die Routinen des BASIC-ROMs.
- **Opcodes:**
  - `$00–$7F`: Variablen laden und speichern (32 schnelle Variablen zu 8 Byte ab `$2800`) sowie Konstanten (`$40` Ganzzahl, `$43` Fließkomma, `$46` Text, `$52` Byte).
  - `$80–$FF`: die übrigen Befehle über die Sprungtabelle. Beispiele: `$D0` gibt Text aus, `$D1`/`$D2` sind `GOTO`/`GOSUB`, `$D4` ist der bedingte Sprung für `IF`, `$E2` steht für `ON … GOTO`, `$CE` für `POKE`, `$E8` für `SYS`. Weitere Variablen liegen zu 7 Byte ab `$2900` (`$FD`/`$FF n`).
- **Prüfung:** Der Decompiler durchläuft den ganzen Zwischencode ohne einen ungültigen Opcode. Die Richtung der Vergleiche ist an der Programmlogik geprüft, z. B. Geräteadresse 8–29 mit `+`/`-` und Taste nur `1`–`6`. Die Variablenbereiche sind am Speicher im Snapshot geprüft. Befehle, die in HD-Tools nicht vorkommen, sind nur aus dem Laufzeitsystem erschlossen.

**Ablauf von HD-Tools laut Listing:**

1. **Start:** `POKE 51/52/55/56` setzen die Speichergrenze auf `$5000`. Rahmen und Hintergrund werden schwarz, die Typnamen kommen in das Feld `V2C71$()`, die Vorgaben für die Blockgrößen in `V2C89()`. Das Unterprogramm `L47FA` schreibt die DATA-Liste mit `FOR I=20480 TO 20598: READ X: POKE I,X` nach `$5000–$5076`. `L45DA` zeigt die Anleitung zum Konfigurationsmodus.
2. **Hauptmenü** (`L2EA4`): `GET` wartet auf eine Taste von 1 bis 6, dann folgt `ON … GOTO`. Bei 6 kommt „PRESS THE RESET BUTTON ON THE HD“ und danach `SYS 64738`.
3. **CMD HD suchen** (`L4248`, vor jedem Menüpunkt): Für die Geräte 8 bis 30 ruft das Programm `POKE 2,G: SYS 20480` auf, also die Routine bei `$5000` mit `OPEN` ohne Namen. Danach steht im Feld `V2BD6()`, ob das Gerät antwortet (aus `PEEK(2)` = ST). Antwortet Gerät 30, liest `M-R $FEA0` drei Bytes. Steht dort „CMD“, wird `V2878 = 30` gesetzt. Sonst erscheint „HD IS NOT SET FOR RE-CONFIGURATION“.
4. **Tabelle lesen** (`L4375`, „READING PARTITION TABLE“): `OPEN 15,30,15`, `PRINT#15,"P-R"`, dann 32-mal `POKE 254,64+I: SYS 20483`. Das ist die fehlerhafte Routine `$5030`. Sie liest die HD-Seiten `$4000–$5FFF` nach `$6000–$7FFF` im C64. Pro Partition gibt es einen Eintrag zu 32 Byte. Der Hänger tritt in einem dieser 32 Aufrufe auf.
5. **Anlegen** (`L3803`):
   - Die erste freie Nummer wird gesucht. Den freien Platz berechnet das Programm aus Startblock und Größe der belegten Partitionen und aus einem Block der HD. Diesen Block holt es über die Auftragsliste (Spur 0, Sektor 5) in den Puffer `$0300` und liest ihn mit `SYS 20483` nach `$5F00`. Was der Block genau enthält, ist nicht weiter untersucht.
   - Nummer, Typ, Größe und Name werden mit `+`/`-`/RETURN eingegeben.
   - Nach „WRITE NEW TABLE TO HD (Y/N)?“ und `Y` folgt `PRINT#15,"P-C"+CHR$(nr)+CHR$(typ)+3 Byte Größe+name$`. Für die Typen 1–5 kommt `PRINT#15,"P-F"+CHR$(nr)` dazu.
6. **Löschen** (`L3F6F`): `PRINT#15,"P-D"+CHR$(nr)`, dann `PRINT#15,"P-H"`.
7. **Standardwerte** (Menüpunkte 1 und 2):
   - Gelesen wird mit `M-R` aus `$03E1` (Geräteadresse) bzw. `$03E2` (Partition).
   - Geschrieben wird mit `M-W` nach `$03E1`/`$03E4` bzw. `$03E2`/`$03E3`.
   - Die Unterprogramme `L430B`/`L4340` lesen und schreiben dazu einen Block über die Auftragsliste der HD: `M-W` nach `$0008` (Spur/Sektor), dann `$80` (lesen) bzw. `$90` (schreiben) nach `$0000`.
   - Beim Ändern der Standardpartition kommt `PRINT#15,"P-I"+CHR$(nr)` hinzu. Damit prüft das Programm, ob die Partition belegt ist („PARTITION NOT ALLOCATED!“).

Die CMD-eigenen Befehle `P-R`, `P-C`, `P-F`, `P-D`, `P-H` und `P-I` kennt das Boot-ROM der HD im Konfigurationsmodus. Nur HD-Tools benutzt sie.

### Bewertung

- **VICE emuliert hier richtig.** Laufwerk und C64 sind taktgenau abgeglichen, und die Leitungen kommen wie geschrieben beim C64 an. Ursache ist das Zusammenspiel von HD-Tools (`$0F` statt `$6F`) und Boot-ROM (Freigabe nach kurzer Quittung bei fremden Befehlen). Auf echter Hardware sollte derselbe Wettlauf auftreten. Geprüft ist das nicht.
- Die Vermutung „Echtzeit im Warp-Modus“ ist damit hinfällig. Eine Meldung an VICE wegen des Hängers ist nicht angebracht. Die Nebenbefunde im Quellcode (Rangfolgefehler, Nebenwirkungen beim Monitorlesen) bleiben davon unberührt.
- Ein Snapshot mit CMD HD lässt sich in VICE 3.9 nicht laden: Fehler `$8F` über den Binary Monitor, über den Textmonitor ein Rücksetzen des Rechners. Deshalb war keine Wiederholung ab dem Snapshot möglich. Das wäre ein eigener, meldbarer Fehler.
- Die langen Pausen mit späterer Fortsetzung (25–190 s) sind kein verwandter Wettlauf, sondern Aussetzer der VM (siehe „Lange Pausen: Aussetzer der VM“).

### Mögliche Behebung im Testdaten-Generator

Nach dem Laden von HD-Tools über den Monitor das Byte `$5043` von `$0F` auf `$6F` setzen. Dann bekommt die HD eine gültige Sekundäradresse, hält DATA wie vorgesehen, und der Wettlauf entfällt.

**Getestet am 15.12.2026, 19:22–19:51** mit `patchtest.py` (Ordner `~/.local/share/cmd-partitionscout/vice_testdata/diag/20261215-patchtest/`). Das Skript prüft vor dem Patch, dass bei `$5042` `A9 0F 20 96 FF` steht, und setzt das Byte mit dem Monitor-Befehl `$02` (mem set). Getestet wurden drei volle Runden `volle_tabelle` ohne Neustart:

| Runde | Dauer | Hänger | Rohabbild gegen `sha256_raw` im Manifest |
|---|---|---|---|
| 1 | 759 s | keiner | identisch |
| 2 | 466 s | keiner | identisch |
| 3 | 459 s | keiner | identisch |

762 Anlegevorgänge liefen ohne Hänger. Ohne Patch wären bei etwa 1 % rund 7 Hänger zu erwarten gewesen. HD-Tools schreibt mit Sekundäradresse 15 also genau dieselbe Tabelle. Elf Partitionen brauchten länger als 5 s, keine davon erreichte die 60-s-Grenze.

## Lange Pausen: Aussetzer der VM

Die langen Pausen mit späterer Fortsetzung fallen mit Aussetzern der VirtualBox-VM zusammen, die im Kernel-Log stehen. Mit der Emulation haben sie nichts zu tun. Die Emulation läuft taktgenau und steht einfach mit der VM still.

| Pause | Meldung im Kernel-Log |
|---|---|
| P192, 148,7 s (Diagnoselauf 18:42) | `rcu_preempt self-detected stall` um 18:41:39 |
| P196, 106,9 s (Diagnoselauf 18:43) | `soft lockup - CPU#6 stuck for 96s` um 18:43:55 |
| P055, 223,5 s (Patchtest 19:27) | `clocksource: Long readout interval … cs_nsec: 223373677954`, also 223,4 s |
| P166, 58,0 s (Patchtest 19:32) | `rtkit-daemon: The canary thread is apparently starving`, VS Code: `No ptyHost heartbeat` |

Kürzere Pausen (5–20 s) stehen nicht immer im Log. Für sie ist ein Aussetzer der VM die naheliegende Erklärung, belegt ist er nicht. Steht die VM länger als 60 s, ohne dass das Skript es bemerkt, kann `HANG_TIMEOUT` einen Hänger melden, der keiner ist.

**Umzug auf Hyper-V (16.12.2026):** Alle Beobachtungen in diesem Dokument stammen aus der VirtualBox-VM (siehe „Umgebung“). Seit dem 16.12.2026 läuft die Entwicklungsumgebung als Gast unter Hyper-V (12 CPUs, 30 GB RAM, sonst gleiches System). Davon erhofft sind mehr Leistung und keine Aussetzer mehr. Der Wettlauf in HD-Tools und Boot-ROM ist davon unabhängig; der Patch von TKSA bleibt nötig. Die langen Pausen sind seitdem verschwunden: `build --all` lief am 16.12.2026 in 23 min 4 s, der längste von 402 Einzelschritten dauerte 8,2 s, ohne Neustart von VICE und ohne Aussetzer im Kernel-Log (siehe `docs/OFFENE_PUNKTE.md`, „Ausreißer bei der Laufzeit des Testdaten-Generators beobachten“).

## Nächste Schritte zur Untersuchung

### Im Quellcode von VICE

- Erledigt am 15.12.2026, siehe „Befunde aus dem Quellcode (VICE 3.9)“. Zeitmodell, Schreibpfad und Änderungen nach 3.9 sind geklärt. Der Konfigurationsmodus ist ein Reset mit gedrückter Taste WP (`drive_cpu_trigger_reset_button`, `drive.c:1090`; Menü in `arch/gtk3/uistatusbar.c:1033`).
- Noch offen: das Protokoll des seriellen Busses auf HD-Seite (`store_prb10`, `read_prb10`, `store_sr10`, `iec_fast_drive_direction`) und auf C64-Seite (`c64/c64fastiec.c`). Dazu gehört die Frage, in welchem Zustand ein Wettlauf beide Seiten warten lässt. Sinnvoll ist das erst mit dem Zustand vom Hänger (siehe unten).

### Weitere Versuche

- **Ohne Warp:** begonnen, siehe „Betrieb ohne Warp“. Vorher muss geklärt sein, warum ohne Warp nichts in der Abbilddatei ankommt. Weder ein Reset der HD noch das Trennen der Abbilddatei vor dem Beenden helfen (die Versuche sind wieder aus dem Werkzeug entfernt). Weitere Ansätze: im Quellcode prüfen, wann die CMD-HD-Emulation in die Abbilddatei schreibt und was im Konfigurationsmodus anders ist als im Installationsmodus; prüfen, ob HD-Tools beim Schreiben einen Befehl schickt, den die HD ohne Warp verpasst (Zeitüberschreitung auf dem Bus); deutlich länger warten.
- **Andere VICE-Version:** mit einer neueren Version (z. B. aus dem SVN-Trunk) prüfen.
- **Zustand beim Hänger festhalten**, bevor VICE beendet wird:
  - Register und Programmzähler des C64 (Monitor-Befehl `$31` „registers get“), daran sieht man, in welcher Schleife HD-Tools wartet
  - Register und Speicher des Laufwerks 8. Im Vorversuch lieferte Speicherbereich 1 über den Monitor nur Nullen; das ist noch zu klären, eventuell muss die Bank des Laufwerks anders angesprochen werden. **Nicht `$8000–$8FFF` lesen:** Dort hat das Lesen Nebenwirkungen auf SCSI und VIA (siehe „Nebenbefunde“).
  - Zustand der IEC-Leitungen (CIA 2 des C64, `$DD00`)
  - Snapshot (`$41` „dump“), damit sich der Hänger später untersuchen und wiederholen lässt. Das ist der beste Weg: Der CMD-HD-Teil des Snapshots enthält den ganzen Laufwerksspeicher (64 KB), den SCSI-Zustand (Phase, Befehl, Adresse, Bytezähler), 8255, beide VIAs und die RTC (`cmdhd_snapshot_write_module`, `cmdhd.c:1520`), und das ohne Nebenwirkungen.
- **Mit dem Werkzeug nachstellen:** `python -m tools.vice_testdata build volle_tabelle`. Hänger erscheinen in der Ausgabe als „HD-Tools hängt seit 60 s beim Lesen der Tabelle (Partition N); VICE wird neu gestartet“. Für die Fehlersuche kann der Neustart in `tools/vice_testdata/build.py` (`MAX_HANG_RESTARTS = 0`) abgeschaltet werden; dann bleibt der Diagnoseordner mit Bildschirmfoto und VICE-Log des Hängers stehen.
- **Ohne das Werkzeug nachstellen:** Im sichtbaren VICE mit HD-Tools von Hand viele Partitionen anlegen. Bei etwa einem Hänger auf 100 Vorgänge ist das mühsam, zeigt aber, ob der Hänger auch ohne Binary Monitor auftritt.

## Diagnosedaten

Die Diagnoseordner liegen außerhalb des Repos unter `~/.local/share/cmd-partitionscout/vice_testdata/diag/`. Jeder enthält `fehler.txt` (Python-Traceback und Bildschirmtext), `fehler.png` (Bildschirmfoto beim Abbruch), `config-1-vorher.png`, `config-2-menue.png`, `config-3-nachher.png` (Klick auf den Konfigurationsmodus) und `vice.log` (Ausgabe aller VICE-Starts des Laufs).

| Lauf | Ordner |
|---|---|
| 2 | `20261215-153945-volle_tabelle` |
| 3 | `20261215-155959-volle_tabelle` |
| 4 | `20261215-160603-volle_tabelle` |
| 5 | `20261215-162126-volle_tabelle` |
| 6 | `20261215-162707-volle_tabelle` |
| 7 | `20261215-164002-alle_typen` |
| 8 | `20261215-164922-volle_tabelle` (erfolgreich, mit 3 Neustarts) |
| Snapshot | `20261215-183235-hangsnap` (Hänger bei Partition 199, Snapshots und Register) |
| Vorgeschichte 1 | `20261215-hangtrace-trace1` (CPU-History beim Zweig `$C9E8`, Fall P019) |
| Vorgeschichte 2 | `20261215-hangtrace-trace2` (Fall P009, mit den Skripten `hangtrace.py`, `tracetools.py`, `replay.py`) |
| Patchtest | `20261215-patchtest` (`patchtest.py`, Lauf mit 762 Anlegevorgängen, Log von `build volle_tabelle` mit Patch) |
| HD-Tools | `20261215-hdtools-konstanten` (`texte.txt`, `data-liste.txt`, `routine-5000.bin`, `routine-5000.asm`; siehe Anhang) |

Auffälligkeiten in `vice.log`, die in allen Läufen gleich sind, also auch ohne Hänger:

- `Warning - ROM ...bootromCMDHD-v2-80.bin: long file (32768), discarding end (16384 bytes).`
- viele `VSync: Sync reset` und `Sound: Warning - Sound buffer overflow (cycle based)`, eine Folge des Warp-Modus mit Sound-Gerät `dummy`
- fehlende ROMs für Drucker und andere Laufwerkstypen (`nl10.bin`, 2000, 4000), die hier nicht gebraucht werden

## Meldung an VICE

- Fehlermeldungen nimmt das VICE-Projekt über den Bug-Tracker auf SourceForge entgegen (Projekt `vice-emu`). Wer die CMD-HD-Emulation geschrieben hat, ist in der Kopfzeile der Quelldateien und in der VICE-Dokumentation nachzulesen.
- Für eine Meldung gehören dazu:
  - VICE-Version und Plattform (siehe „Umgebung“)
  - Kommandozeile und Konfigurationsmodus über das Menü
  - Ablauf mit HD-Tools 1.12 und HD-DOS 1.92
  - Häufigkeit (etwa einmal auf 100 Anlegevorgänge)
  - Bildschirm beim Hänger, `vice.log`
  - nach Möglichkeit ein Snapshot vom Hänger
- Vor der Meldung klären: Tritt der Hänger auch ohne Warp, ohne Binary Monitor und mit der aktuellen VICE-Version auf? Laut Trunk-Historie ist eine Besserung durch eine neuere Version unwahrscheinlich.
- Unabhängig vom Hänger meldbar: der Rangfolgefehler in `cmdhd_reset` (`cmdhd.c:1265`) und die Nebenwirkungen beim Lesen von `$8000–$8FFF` des Laufwerks über den Monitor (siehe „Nebenbefunde“).

## Umgehung im Testdaten-Generator

**Seit 15.12.2026 Behebung statt Umgehung:** `start_hdtools` in `tools/vice_testdata/hdtools.py` ruft nach dem Hauptmenü `patch_hdtools` auf. Die Funktion prüft über den Binary Monitor, dass bei `$5042` `A9 0F 20 96 FF` steht, und setzt `$5043` auf `$6F` (Befehl `$02`, `Monitor.mem_set`). Steht dort etwas anderes, etwa bei einer anderen Version von HD-Tools, bricht sie mit `HdToolsError` ab.

Die Neustart-Umgehung bleibt als Absicherung, etwa für einen langen Aussetzer der VM. Erscheint nach `4` 60 s lang keine Eingabezeile (`HANG_TIMEOUT`), meldet `create_partition` einen `HangError`. `build.py` beendet dann VICE, startet es frisch, schaltet den Konfigurationsmodus wieder ein und legt dieselbe Partition noch einmal an, seit dem Patch höchstens 5-mal je Szenario (`MAX_HANG_RESTARTS`, vorher 20).

**`build --all` mit Patch (15.12.2026, 20:55):** 542 s ohne einen Neustart von VICE. Vorher dauerte der Lauf 10–16 min. `volle_tabelle` brauchte 465 s für 254 Partitionen. Alle vier Szenarien (`alle_typen`, `hinter_dateiende`, `leer`, `volle_tabelle`) sind `UNVERÄNDERT`, also byte-gleich mit den eingecheckten Abbildern. Das Log liegt unter `20261215-patchtest/build-all.log`. Für die späteren Schritte, in denen schon geschrieben wird, gilt eine Wartezeit von 300 s mit Abbruch (`CREATE_TIMEOUT`).

Weitere Details: `specs/021-vice-testdaten-generator/research.md` (R11, R13) und der offene Punkt „Hänger in HD-Tools klären“ in `docs/OFFENE_PUNKTE.md`.

## Anhang: Texte und DATA-Liste aus `hd-tools.64`

Ausgelesen am 15.12.2026 aus `hd-tools.64` der System-Disk `ZAK256_HDUTILS_HDDOS_V1.92_CRC32_907F3178.d64`. Die Datei ist mit Petspeed kompiliert. Den BASIC-Quelltext gibt es nicht mehr (siehe „Versionen und Quelltext von HD-Tools“). Lesbar sind nur die Konstanten.

### Texte

Petspeed legt jede Textkonstante als `F` + Längenbyte + Text ab. Darüber wurden 117 Texte gefunden. Texte nur aus Leerzeichen oder Grafikzeichen fehlen, z. B. das leere Typfeld aus vier Leerzeichen. Die Adresse gibt an, wo der Text im geladenen Programm steht (Ladeadresse `$0801`). Steuerzeichen sind wie bei `petcat` geschrieben, `|` ist der senkrechte Grafikstrich (`$DD`). Wo welcher Text benutzt wird, zeigt das Listing von HD-Tools (nicht im Repo, siehe „Petspeed-Zwischencode entschlüsselt“).

Neben `M-R` und `M-W` schickt HD-Tools die CMD-eigenen Befehle `P-R` und `P-H` (beim Löschen) an die HD.

```
$2CEF  "NATV"
$2CF8  "1541"
$2D01  "1571"
$2D0A  "1581"
$2D13  "81-C"
$2D1C  "PBUF"
$2D25  "FORN"
$2D9C  "{wht}       PRESS (+) OR (-) TO ADJUST"
$2DC1  "        PRESS (RETURN) TO ACCEPT  "
$2DE6  "{wht}           CMD HD NOT PRESENT"
$2E08  "{wht}   HD IS NOT SET FOR RE-CONFIGURATION"
$2E31  "{clr}{cyn}             HD-TOOLS V1.12"
$2E51  "{down}{yel}           D.COTTON M.FELLOWS"
$2E74  "             (C)1990 C.M.D."
$2EAF  "{down}{down}{down}{wht}    (1) CHANGE DEFAULT DEVICE NUMBER"
$2EDB  "{down}    (2) CHANGE DEFAULT PARTITION"
$2F00  "{down}    (3) VIEW CURRENT PARTITION TABLE"
$2F29  "{down}    (4) CREATE A NEW PARTITION"
$2F4C  "{down}    (5) DELETE AN OLD PARTITION"
$2F70  "{down}    (6) RETURN TO BASIC"
$2F8E  "{wht}    PRESS A KEY (1-6) FOR SELECTION"
$2FB8  "1"
$2FBE  "6"
$2FE0  "{clr}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}    PRESS THE RESET BUTTON ON THE HD"
$301E  "{clr}{cyn}      CHANGE DEFAULT DEVICE NUMBER"
$3049  "{down}{down}{wht}          SERIAL DEVICE STATUS"
$3098  "{cyn} DEVICE #"
$30AD  ": {wht}"
$30BC  "UNUSED"
$30C8  "ACTIVE"
$30D1  "{cyn}  DEVICE #"
$30EA  ": {wht}"
$30FC  "UNUSED"
$3109  "ACTIVE"
$3139  "M-R"
$3161  "{up}{up}{up}{up}{up}{yel}    HDOS DEFAULT DEVICE NUMBER IS {wht}"
$3198  "{wht}      CHANGE DEFAULT VALUE? (Y/N)"
$31C2  "Y"
$31C8  "N"
$31D4  "N"
$31EA  "{up}{up}{up}{up}{up}{yel}    HDOS DEFAULT DEVICE NUMBER IS {wht}{rvon}"
$3260  "{up}{up}{up}{up}{up}{yel}    HDOS DEFAULT DEVICE NUMBER IS {wht}"
$32A2  "     WRITE NEW DEFAULT TO HD? (Y/N)    "
$32CF  "Y"
$32D5  "N"
$32E1  "N"
$32F7  "M-W"
$3310  "M-W"
$333F  "{clr}{cyn}        CHANGE DEFAULT PARTITION"
$338D  "M-R"
$33B5  "{home}{down}{down}{down}{down}{yel}        DEFAULT PARTITION IS {wht}"
$33EA  "{wht}      CHANGE DEFAULT VALUE? (Y/N)"
$3414  "Y"
$341A  "N"
$3426  "N"
$343C  "{home}{down}{down}{down}{down}{yel}        DEFAULT PARTITION IS {wht}{rvon}"
$34B5  "{home}{down}{down}{down}{down}{yel}        DEFAULT PARTITION IS {wht}"
$34EF  "     WRITE NEW DEFAULT TO HD? (Y/N)    "
$351C  "Y"
$3522  "N"
$352E  "N"
$354C  "P-R"
$3588  "M-W"
$35A1  "M-W"
$35CE  "{wht}        PARTITION NOT ALLOCATED!"
$3609  "{clr}{cyn}      VIEW CURRENT PARTITION TABLE"
$36C1  "{wht}{rght}...NOT IN USE...{rght}     {rght}    "
$376D  "{wht}  USE (+) AND (-) FOR MORE PARTITIONS"
$3799  "       OR PRESS (RETURN) TO EXIT"
$3803  "{clr}{cyn}          CREATE NEW PARTITION"
$3863  "NO PARTITION AVAILABLE"
$39D4  "BLOCKS AVAILABLE:{wht}"
$3A09  "{down}{down}      INSUFFICIANT SPACE AVAILABLE"
$3C6A  "          {wht}ENTER PARTITION NAME"
$3E44  "{wht}      WRITE NEW TABLE TO HD (Y/N)?"
$3E6D  "Y"
$3E73  "N"
$3E7F  "N"
$3EC1  "{clr}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down} YOU MAY RE-FORMAT THIS PARTITION AFTER"
$3EF7  "  CREATING IT BY USING THE NEW COMMAND{home}"
$3F6F  "{clr}{cyn}            DELETE PARTITION"
$3FCD  "NO PARTITION AVAILABLE"
$40A7  "{wht}  USE (+) AND (-) FOR MORE PARTITIONS"
$40D3  "      OR PRESS (RETURN) TO SELECT"
$4156  "      {wht}DELETE THIS PARTITION? (Y/N)"
$417F  "Y"
$4185  "N"
$4191  "N"
$419B  "{clr}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}{wht}          DELETING PARTITION"
$41CB  "          {wht}PLEASE BE PATIENT..."
$4208  "P-H"
$4213  "{clr}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}{wht}           PARTITION DELETED."
$4282  "M-R"
$42B0  "CMD"
$42C1  "{home}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}{down}      PRESS ANY KEY TO CONTINUE..."
$430E  "M-W"
$432A  "M-W"
$4343  "M-W"
$435F  "M-W"
$4375  "{home}{down}{down}        READING PARTITION TABLE"
$43BD  "P-R"
$4411  "   |{yel}NO.{cyn}|      {yel}NAME      {cyn}|{yel}BLKS.{cyn}|{yel}TYPE{cyn}|"
$4526  "   |{yel}NO.{cyn}|      {yel}NAME      {cyn}|{yel}BLKS.{cyn}|{yel}TYPE{cyn}|"
$45E5  "{down}{wht}   BEFORE CONTINUING YOU SHOULD PLACE"
$4610  "    YOUR HD INTO CONFIGURATION MODE."
$4638  "{down}   1. PRESS AND HOLD DOWN THE WRITE"
$4660  "      PROTECT SWITCH."
$4679  "{down}   2. WHILE HOLDING DOWN THE WRITE"
$46A0  "      PROTECT SWITCH, PRESS THE RESET"
$46C9  "      SWITCH ONCE AND RELEASE IT."
$46EE  "{down}   3. CONTINUE TO HOLD DOWN THE WRITE"
$4718  "      PROTECT SWITCH UNTIL THE"
$473A  "      ACTIVITY LED'S STAY OFF."
$475C  "{down}   4. RELEASE THE WRITE PROTECT"
$4780  "      SWITCH. IF THE WRITE PROTECT"
$47A6  "      LED IS LIT, PRESS AND RELEASE"
$47CD  "      THE WRITE PROTECT SWITCH AGAIN."
```

### DATA-Liste (Leseroutine `$5000–$5076`)

Die einzige DATA-Liste im Programm, 119 Werte ab Offset 8638 der Datei (Adresse `$29BD`). Petspeed legt jeden Wert als Längenbuchstabe (`A`–`C`), Dezimaltext und Bytewert ab, z. B. `B76` + `$4C`. Das Programm schreibt die Werte zur Laufzeit nach `$5000`. Hier sind sie in Zeilen zu je 16 Werten umgebrochen. Der Fehler ist der vierte Wert in Zeile 5 (der 68. Wert): `15` statt `111`.

```
DATA 76,6,80,76,48,80,169,0,133,144,169,0,32,189,255,169
DATA 2,166,2,160,15,32,186,255,32,192,255,162,2,32,201,255
DATA 165,144,133,2,169,2,32,195,255,32,204,255,96,77,45,82
DATA 169,30,32,177,255,169,111,32,87,80,32,174,255,169,30,32
DATA 180,255,169,15,32,150,255,160,0,32,165,255,145,251,200,208
DATA 248,32,171,255,230,252,96,32,147,255,162,0,189,45,80,32
DATA 168,255,232,224,3,144,245,165,253,32,168,255,165,254,32,168
DATA 255,169,255,32,168,255,96
```

Zurückübersetzt:

```
5000  4C 06 50  JMP $5006
5003  4C 30 50  JMP $5030
5006  A9 00     LDA #$00
5008  85 90     STA $90
500A  A9 00     LDA #$00
500C  20 BD FF  JSR $FFBD
500F  A9 02     LDA #$02
5011  A6 02     LDX $02
5013  A0 0F     LDY #$0F
5015  20 BA FF  JSR $FFBA
5018  20 C0 FF  JSR $FFC0
501B  A2 02     LDX #$02
501D  20 C9 FF  JSR $FFC9
5020  A5 90     LDA $90
5022  85 02     STA $02
5024  A9 02     LDA #$02
5026  20 C3 FF  JSR $FFC3
5029  20 CC FF  JSR $FFCC
502C  60        RTS 
502D  4D 2D 52  "M-R"
5030  A9 1E     LDA #$1E
5032  20 B1 FF  JSR $FFB1
5035  A9 6F     LDA #$6F
5037  20 57 50  JSR $5057
503A  20 AE FF  JSR $FFAE
503D  A9 1E     LDA #$1E
503F  20 B4 FF  JSR $FFB4
5042  A9 0F     LDA #$0F
5044  20 96 FF  JSR $FF96
5047  A0 00     LDY #$00
5049  20 A5 FF  JSR $FFA5
504C  91 FB     STA ($FB),Y
504E  C8        INY 
504F  D0 F8     BNE $5049
5051  20 AB FF  JSR $FFAB
5054  E6 FC     INC $FC
5056  60        RTS 
5057  20 93 FF  JSR $FF93
505A  A2 00     LDX #$00
505C  BD 2D 50  LDA $502D,X
505F  20 A8 FF  JSR $FFA8
5062  E8        INX 
5063  E0 03     CPX #$03
5065  90 F5     BCC $505C
5067  A5 FD     LDA $FD
5069  20 A8 FF  JSR $FFA8
506C  A5 FE     LDA $FE
506E  20 A8 FF  JSR $FFA8
5071  A9 FF     LDA #$FF
5073  20 A8 FF  JSR $FFA8
5076  60        RTS
```

- `$5006–$502C`: `OPEN 2,dev,15` ohne Namen. Der Statuswert ST wird in `$02` zurückgegeben. Vermutlich prüft das Programm so, ob ein Gerät vorhanden ist (Anzeige „SERIAL DEVICE STATUS“ unter Menüpunkt 1). Aus dem Code geschlossen, nicht geprüft.
- `$5030–$5056`: eine Seite des HD-Speichers lesen. Die Adresse steht in `$FD/$FE`, das Ziel in `$FB/$FC`. Bei `$5042` steht `TKSA $0F`, richtig wäre `$6F`.
- `$5057–$5076`: `SECOND`, dann `M-R`, die Adresse und die Anzahl `$FF`. Gelesen werden aber 256 Bytes.
