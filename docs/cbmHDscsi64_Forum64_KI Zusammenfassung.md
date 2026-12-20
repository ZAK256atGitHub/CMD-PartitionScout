# cbmHDscsi64 – Management-Utility für die CMD-HD
### Technische Zusammenfassung des Forum64-Threads „WIP: cbmHDscsi64 – Neues Management Utility für CMD-HD“

> **Quelle:** Forum64, Unterforum „Anwenderprogramme“, Thread 99721, Seiten 1–5 (Beiträge #1–#94, Zeitraum 23.02.2020 – 14.03.2024).
> Thread-URL: <https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/>
>
> Quellenverweise stehen im Text als **[#n]** und beziehen sich auf die Beitragsnummer im Thread. Die direkten Links zu allen Beiträgen stehen im [Quellenverzeichnis](#14-quellenverzeichnis) am Ende.
> Der Inhalt ist eine sinngemäße Aufbereitung in eigenen Worten (keine wörtliche Kopie der Beiträge). Der Autor der Speicherkarte schreibt selbst, dass er keine Gewähr für Vollständigkeit oder Richtigkeit übernimmt [#86].
>
> Erstellt am 12.12.2026.

---

## Inhaltsverzeichnis

1. [Überblick über das Projekt](#1-überblick-über-das-projekt)
2. [Beteiligte und Testsysteme](#2-beteiligte-und-testsysteme)
3. [Grundlagen: CMD-HD, SCSI-IDs und Speichererweiterung](#3-grundlagen-cmd-hd-scsi-ids-und-speichererweiterung)
4. [Aufbau eines CMD-formatierten Mediums (Media Map)](#4-aufbau-eines-cmd-formatierten-mediums-media-map)
5. [Hardware-Block / Gerätetabelle ($0500–$05FF) und die 55-Geräte-Grenze](#5-hardware-block--gerätetabelle-0500-05ff-und-die-55-geräte-grenze)
6. [Funktionen von cbmHDscsi64](#6-funktionen-von-cbmhdscsi64)
7. [Menüstruktur](#7-menüstruktur)
8. [Partitionen: Anlegen, Löschen, Kopieren, Foreign Mode](#8-partitionen-anlegen-löschen-kopieren-foreign-mode)
9. [Formatieren, Initialisieren, Verify, Wipe](#9-formatieren-initialisieren-verify-wipe)
10. [Entwicklung, Toolchain, Compiler und C128-Kompatibilität](#10-entwicklung-toolchain-compiler-und-c128-kompatibilität)
11. [Versionshistorie](#11-versionshistorie)
12. [Testberichte, Fehlermeldungen und Hardware-Erfahrungen](#12-testberichte-fehlermeldungen-und-hardware-erfahrungen)
13. [Bekannte Einschränkungen, Hinweise und Tipps](#13-bekannte-einschränkungen-hinweise-und-tipps)
14. [Quellenverzeichnis](#14-quellenverzeichnis)

---

## 1. Überblick über das Projekt

| Merkmal | Inhalt | Quelle |
|---|---|---|
| Programmname | **cbmHDscsi64** | [#1] |
| Autor | *darkvision* | [#1], [#86] |
| Zielplattform | C64 (BASIC V2); C128 nur „ohne Gewähr“, später mit Anpassungen im 64er- und 128er-Modus (40/80 Zeichen) lauffähig | [#1], [#28], [#57], [#69] |
| Sprache | Vollständig **BASIC V2**; nur etwas Assembler-Code, der direkt **in der CMD-HD** ausgeführt wird. Kein POKE (außer Bildschirmfarbe), kein PEEK, kein SYS | [#1], [#8] |
| Zweck | Eine CMD-HD und ein SCSI-Gerät wählen, das Medium formatieren/initialisieren, Partitionen anlegen und löschen – alles **ohne Tasten an der CMD-HD** (kein Installations- oder Konfigurationsmodus nötig, mit Ausnahmen) | [#1], [#19] |
| Motivation | Bisherige Werkzeuge (CMD-Originalprogramme, HD-ZIP(AL)-Utilities, SCSIConnect, SCSI-Manager) sind verstreut, teils nur auf dem C128 lauffähig, erfordern Tastendrücke an der HD oder bauen aufeinander auf | [#1], [#4], [#6] |
| Status | Anfangs „Proof of Concept“, nicht optimiert und eher langsam; ab v0.05 vom Autor als im Kern „fertig“ bezeichnet | [#1], [#72] |
| Ersetzt | Kann laut Autor **HDTOOLS.64** ersetzen | [#26] |
| GEOS-Version | Gibt es nicht. Zum Wechseln des SCSI-Laufwerks unter GEOS dient **geoHDscsi**; die Einrichtung der CMD-HD erfolgt nur unter BASIC | [#90] |
| Downloads | GitLab (2020): `gitlab.com/mkslack/Area6510` → `releases/cbmHDscsi64`; später Bitbucket: `bitbucket.org/mkgit64/area6510` (dort u. a. `releases/cbmhdscsi64-0.07.zip`) | [#28], [#85], [#90] |

**Abgrenzung:** Das Kopieren/Sichern von Partitionen kommt **nicht** in cbmHDscsi64 (zu wenig BASIC-Speicher, und es gehört nicht zum HD-Management). Dafür ist ein eigenes Programm vorgesehen; im Thread wird später **cbmSCSIcopy64** erwähnt [#46], [#48], [#60], [#80], [#82].

---

## 2. Beteiligte und Testsysteme

| Nutzer | Rolle / Hardware (laut Thread) | Quelle |
|---|---|---|
| **darkvision** | Entwickler. Nutzt im Alltag 3× SD2IEC; testet mit Turbo Chameleon 64 v2 (TC64v2), SCSI2SD (intern) und Iomega ZIP (extern, SCSI-ID 5); Hardware kam durch eine Spende | [#1], [#8], [#22], [#27] |
| **Jojo** | Hauptsystem: CMD-HD (SD, SCSI-ID 0, Gerät 8, Startpartition 1) mit CD-ROM (ID 1), JAZ (ID 4), MO (ID 5) intern und ZIP (ID 6) extern; zweite CMD-HD (Gerät 12, ID 0) mit eingebautem MO-Laufwerk. Tests auf C128DCR im 64er- und 128er-Modus, SCPU, RAMLink, FD2000, SD2IEC | [#25], [#36], [#52], [#69] |
| **C=Mac** | Internes SCSI2SD auf ID 0, Controller auf ID 10(?), externes ZIP (250) auf ID 5; früher ein von Dritten modifiziertes ROM (Start-ID 5) nach Ausfall der HD20 | [#30], [#45] |
| **Larry** | Rear Admiral Thunderdrive, JAZ 1 GB, C64C mit Turbo Chameleon V1; Entwickler von C*BASE | [#10], [#74] |
| **skern** | Eigene Lösung für Wechselmedien über feste Partitionstabelle auf HD0 | [#16] |
| **Nelson** | CMD-HD auf SCSI2SD umgebaut | [#11], [#24] |
| **ZAK256** | Fragen zum Hardware-Block / max. Geräteanzahl (2024) | [#84], [#87] |
| **OliverW.** | Hinweis auf nicht sichtbare Bildanhänge | [#2] |

---

## 3. Grundlagen: CMD-HD, SCSI-IDs und Speichererweiterung

### 3.1 System Area
Die „System Area“ eines CMD-HD-Mediums wird durch **CREATE SYS** und **REWRITE DOS** angelegt. Sie enthält u. a. den System-Header, HD-DOS, GEOS-OS, die Gerätetabelle ($xx:0500–$xx:05DF) und die Partitionstabelle [#15].

### 3.2 Zwei Wege, den Speicher zu erweitern [#15]

| Methode | Funktionsweise | Vor-/Nachteile |
|---|---|---|
| **1) ADD DRIVE** | Speicher eines weiteren SCSI-Laufwerks (ID 1–6) wird an die interne Platte (ID 0) angehängt und in die Gerätetabelle ab $xx:0500 eingetragen | Wechselmedium kann danach praktisch nicht mehr getauscht werden, weil es Teil des Gesamtspeichers ist. Früher sinnvoll (z. B. 2× 20 MB zu 40 MB, vergleichbar RAID 0), heute laut Autor überflüssig, da schon eine 1-GB-SD-Karte reicht |
| **2) Austausch des aktiven SCSI-Geräts** | Per Software (scsiConnect, HD-ZIP, geoHDscsi) wird die interne Platte (ID 0) abgeschaltet und z. B. ein ZIP am externen DB25-SCSI-Port (ID 5) aktiviert | Das externe Laufwerk ist dann eine eigenständige „Festplatte“; Medien können jederzeit gewechselt werden. Nach dem Ausschalten ist wieder die interne Platte Standard |

**Wichtig für Methode 2** [#15], [#17], [#49]:
- Auch das externe Medium braucht eine eigene **System Area inkl. Partitionstabelle**. Ohne sie verhält sich eine ZIP-Disk wie eine unformatierte interne Platte.
- Mindestens die Kennung **„CMD HD“** im System-Header muss vorhanden sein, weil z. B. scsiConnect vor dem Aktivieren prüft, ob eine gültige System Area existiert.
- Die Gerätetabelle der internen Platte bleibt unverändert; nach einem RESET ist immer wieder die interne Platte aktiv.
- Jedes Medium hat seine **eigene Partitionstabelle**; `@$=P` zeigt nur die Partitionen des aktiven SCSI-Geräts.
- Medien werden **nur einmal** vorbereitet; danach kann beliebig zwischen interner Platte und externem Laufwerk gewechselt werden (das gibt es seit scsiConnect von 2003).
- Ob beim Wechsel ein Medium ausgeworfen wird, hängt vom Programm ab (bei geoHDscsi optional) [#17].
- **Nicht hot-plug-fähig:** Nach einem Diskwechsel im ZIP muss das Laufwerk neu aktiviert werden (cbmHDscsi64, SCSIConnect oder geoHDscsi), damit die neue Partitionstabelle gelesen wird [#49].

### 3.3 Alternative Lösung von skern [#16], [#17], [#49]
skern trägt die festen Größen von Wechselmedien (z. B. ZIP 100/250 MB) per Tool direkt in die Partitionstabelle von HD0 ein. Nachteil: Alle Medien müssen dasselbe starre Partitionslayout haben; wird eine Partition gelöscht und mit anderem Format neu angelegt, passen die anderen Disks nicht mehr. Vorteil: Partitionen lassen sich ohne Zusatzprogramm zwischen Geräten kopieren, und Medienwechsel sind unproblematischer. darkvision vergleicht das mit ADD DRIVE.

### 3.4 Standard-SCSI-ID und ROM [#22]–[#25], [#30]–[#32]
- Die CMD-HD holt sich nach dem Einschalten die Geräteadresse vom Standardgerät, normalerweise **SCSI-ID 0** (das **Original-ROM geht von ID 0 aus**).
- Fehlt ein Gerät mit ID 0, sucht der Controller mit dem Original-ROM lange danach und probiert erst nach mehreren Resets andere IDs (Erfahrung von C=Mac nach Ausfall der HD20). Ein modifiziertes ROM mit Start-ID 5 löste das.
- cbmHDscsi64 erlaubt das Ändern der **Standard-Geräteadresse** nur, wenn SCSI-Gerät #0 aktiv ist. Bei einem Custom-ROM wäre diese Abfrage hinderlich; sie ließe sich notfalls entfernen.
- Die **Standard-Partition** kann pro Medium gesetzt werden: Jede ZIP-Disk kann eine eigene Standard-Partition haben, die beim Wechsel der SCSI-ID aktiviert wird (nicht beim bloßen Diskwechsel).

---

## 4. Aufbau eines CMD-formatierten Mediums (Media Map)

Die Media Map (Datei `cmd-hd-media-map.txt`, **Version V1.02 vom 16.02.2020**, von darkvision) entstand durch Analyse einer frisch formatierten SD-Karte in einem SCSI2SD; die Karte wurde unter Linux mit `dd if=/dev/sdX of=sdcard.img` ausgelesen [#86]. Ursprünglich lag sie auf GitLab (`doc/cbmhdscsi64/reference/cmd-hd-media-map.txt`), diese Seite existiert laut Autor nicht mehr; der Inhalt wurde im Thread als Code-Block nachgereicht [#1], [#84], [#86].

**Änderungsstand der Map** [#86]:
- **V1.01 (09.02.2020):** $0500–$05FF als „Hardware-Block“ identifiziert (vgl. Utility ADD DRIVE); Liste fasst bis zu 55 Geräte, letzter Eintrag muss $FF sein und bildet mit dem folgenden $00 das Listenende.
- **V1.02 (16.02.2020):** Infos zum System-Header $0400–$04FF aus REWRITE DOS ergänzt (wird beim Schreiben von HD-DOS und GEOS-OS verwendet).

Adressnotation: `$BBBB:OOOO` = 64-KB-Bereich : Offset (Byte-Adresse auf dem Medium).

### 4.1 Gesamtübersicht

| Bereich | Inhalt |
|---|---|
| `$0000:0000 – $0002:FFFF` | Standardmäßig ungenutzt (Startblockadresse = 3). CREATE.SYS legt in jedem 64-KB-Bereich einen leeren Sektor an: bei `$0000:0500`, `$0001:0500`, `$0002:0500` (jeweils bis `…05FF`). Diese werden gelöscht, damit nur **ein** System-Header existiert. SCSI-Connect sucht diesen Header zur Prüfung auf eine gültige Systempartition |
| `$0003:0000 – $0003:03FF` | vermutlich ungenutzt |
| `$0003:0400 – $0003:04FF` | System-Header (Inhalt der Datei „SYSTEM HEADER“ von der CMD-HD-Utility-Disk) → siehe 4.2 |
| `$0003:0500 – $0003:05FF` | Hardware-Block (Gerätetabelle) → siehe Kapitel 5 |
| `$0003:0600 – $0003:0DFF` | vermutlich ungenutzt |
| `$0003:0E00 – $0003:79FF` | **CMD-HD DOS** |
| `$0003:7A00 – $0003:7DFF` | vermutlich ungenutzt |
| `$0003:7E00 – $0003:7FFF` | **CMD-HD GEOS-OS** |
| `$0003:8000 – $0003:FFFF` | vermutlich ungenutzt |
| `$0004:0000 – $0004:1FFF` | **Partitionstabelle**: 256 Einträge à 32 Byte → siehe 4.3 |
| `$0004:2000 – $FFFF:FFFF` | Partitionsdatenbereich, max. 8 GB |

### 4.2 System-Header $0400–$04FF

| Offset | Bedeutung |
|---|---|
| $0400 | unbekannt |
| $0401 | Größe der HD-DOS-Datei in 256-Byte-Blöcken |
| $0402/$0403 | Lage von HD-DOS in der System Area |
| $0404/$0405 | Prüfsumme der HD-DOS-Datei |
| $0406–$040F | unbekannt |
| $0410–$0417 | Version CMD-HD-DOS (1.92) |
| $0418–$041F | Datum CMD-HD-DOS (03/22/96) |
| $0420–$043F | unbekannt |
| $0440 | unbekannt |
| $0441 | Größe der GEOS-OS-Datei in 256-Byte-Blöcken |
| $0442/$0443 | Lage von GEOS-OS in der System Area |
| $0444/$0445 | Prüfsumme der GEOS-OS-Datei |
| $0446–$044F | unbekannt |
| $0450–$0457 | Version GEOS-OS (2.00) |
| $0458–$045F | Datum GEOS-OS (03/22/96) |
| $0460–$04FF | unbekannt |

Unbekannte Bytes im Bereich $0400–$05FF initialisiert cbmHDscsi64 genauso wie llformat/create.sys [#12].

### 4.3 Partitionstabelle ($0004:0000–$0004:1FFF), Eintrag à 32 Byte

| Offset | Bedeutung |
|---|---|
| $00/$01 | Link-Zeiger / ungenutzt |
| $02 | Partitionstyp |
| $03/$04 | ungenutzt |
| $05–$14 | Partitionsname (16 Zeichen) |
| $15–$17 | Startadresse in 512-Byte-Blöcken (3 Byte) |
| $18–$1C | reserviert ($00) |
| $1D–$1F | Partitionsgröße in 512-Byte-Blöcken (3 Byte) |

**Rechenbeispiele** [#86]:
- Erste Partition beginnt bei `$0004:2000` → `$42000 / 256 / 2` = `$00:0210` (512-Byte-Blöcke) → gespeichert als `$00,$02,$10`.
- Eine 1581-Partition braucht 3200 Blöcke à 256 Byte = `$00:0640` Blöcke à 512 Byte (`$640 × 2 = 3200`).
- **8-GB-Grenze:** Mit 3-Byte-Startadressen sind maximal `$FF:FFFF` Sektoren × 512 Byte ≈ 8 GB adressierbar.

---

## 5. Hardware-Block / Gerätetabelle ($0500–$05FF) und die 55-Geräte-Grenze

Laut Map noch „zu verifizieren“ [#86].

| Offset | Bedeutung |
|---|---|
| $0500–$0536 | Geräteliste (55 Einträge). Byte-Aufbau: oberes Nibble = SCSI-Geräteadresse, unteres Nibble = SCSI-LUN |
| $0537 | Muss $FF sein (Listenende); nicht für ein Gerät nutzbar, weil an der zugehörigen Stelle die Startadresse des „nächsten“ Geräts stehen kann |
| $0538 | Startadresse erstes Gerät – High-Byte |
| $0539–$056F | Startadresse jeweils nächstes Gerät – High |
| $0570 | Startadresse erstes Gerät – Mid-Byte |
| $0571–$05A7 | Startadresse nächstes Gerät – Mid |
| $05A8 | Startadresse erstes Gerät – Low-Byte |
| $05A9–$05DF | Startadresse nächstes Gerät – Low |
| $05E0 | unbekannt |
| $05E1 | **Standard-Geräteadresse** der CMD-HD |
| $05E2 | **Standard-Partition** der CMD-HD |
| $05E3 | Partitionsnummer? (vgl. CREATE.SYS, Zeilen 1550–1570) |
| $05E4 | Geräteadresse bzw. SWAP-Modus: bei aktivem Swap-8/9 = $88 bzw. $89, sonst die Geräteadresse (vgl. CREATE.SYS, Zeilen 1550–1570) |
| $05E5–$05EF | unbekannt |
| $05F0–$05FF | **Erkennungscode** für Utilities: `43 4D 44 20 48 44 20 20` („CMD HD  “) gefolgt von `8D 03 88 8E 02 88 EA 60` |

Bei der Version v0.03 stellte darkvision fest, dass die Standard-Laufwerksadresse/-Partition an **weiteren Adressen** des Hardware-Blocks gespeichert wird, und passte das Programm an [#49].

### 5.1 Beispielwerte [#86]

| Adresse | SD-Karte 1 GB | Iomega ZIP 100 MB |
|---|---|---|
| $0500 (ID×16 + LUN) | $00 (ID 0, LUN 0) | $50 (ID 5, LUN 0) |
| $0538 (Start 1. Gerät, High) | $00 | $00 |
| $0539 (Start 2. Gerät, High) | $1E | $03 |
| $0570 (Start 1. Gerät, Mid) | $00 | $00 |
| $0571 (Start 2. Gerät, Mid) | $46 | $00 |
| $05A8 (Start 1. Gerät, Low) | $00 | $00 |
| $05A9 (Start 2. Gerät, Low) | $00 | $00 |

### 5.2 Warum nur 55 statt 56 Geräte? [#87], [#88]
Theoretisch wären SCSI-ID 0–6 × LUN 0–7 = **56 Geräte** möglich. Erklärung von darkvision:
- Für jedes Gerät steht in den Startadress-Tabellen (ab $0538, je 56 Byte für High/Mid/Low) die Startadresse; die Startadresse des **folgenden** Eintrags bildet zugleich die Endadresse und damit die Größe des aktuellen Geräts.
- Für ein 56. Gerät gäbe es keinen Platz mehr, um dessen Ende/Größe zu speichern. Es fehlt also **keine bestimmte ID/LUN-Kombination**; es passen nur 55 Einträge in die Liste. Der letzte Eintrag ($FF) wird von ADD DRIVE weder überschrieben noch genutzt.
- Vermutung: Die Belegung ab $05E0 war bereits festgelegt, als man merkte, dass drei Byte fehlen.

**Logik aus der kommentierten AddDrive.bas** (Zeilen 2720–2830, sinngemäß) [#88]:
1. Startadresse des Geräts aus drei Tabellen lesen: `sb = hi·65536 + mid·256 + lo` (Offsets `ha+i+56`, `ha+i+112`, `ha+i+168`).
2. Neue Startadresse für das nächste Gerät: `nb = sb + cb + 1` (Kapazität plus **ein zusätzlicher leerer Sektor** als Abstand zwischen zwei Geräten).
3. `nb` in High/Mid/Low zerlegen und an `ha+i+57`, `ha+i+113`, `ha+i+169` schreiben – deshalb ist der letzte Tabelleneintrag nicht für ein weiteres Gerät nutzbar.

---

## 6. Funktionen von cbmHDscsi64

### 6.1 Geräteverwaltung
- **CMD-HD suchen** und neue CMD-HD wählen [#35].
- **SCSI-Gerät wählen (F5)**: Gerät wird nur *ausgewählt*, nicht aktiviert – danach kann es formatiert werden [#35].
- **SCSI-Gerät setzen/aktivieren (F7)**: aktiviert das Laufwerk wie SCSIConnect; bei einem unformatierten Laufwerk ggf. problematisch [#35].
- **Medium auswerfen** (Eject), ab v0.05 im Bereich „Device“ [#35], [#70].
- **Gerät anhalten** (Halt device) [#35].
- **CMD-HD-Konfigurationsmodus aktivieren** („Enable CMD-HD config mode“) [#26], [#35].
- **Standard-Geräteadresse** und **Standard-Partition** ändern (Adresse nur bei aktivem SCSI-Gerät #0) [#22].
- **Statuszeile** zeigt aktuelle HD-Adresse/SCSI-ID, das Laufwerk mit den Systemdateien (L:xx) sowie – nach Analyse der Partitionstabelle – die nächste freie Partition und die verbleibenden freien Blöcke [#37].

### 6.2 Systemdateien
Zum Formatieren werden von der CMD-HD-Utility-Diskette drei Dateien benötigt: **„system header“**, **„hdos v1.92“**, **„geos/hd v2.00“** – am besten auf das D64 kopieren [#28].
- „Check sysfiles“ / „Verify sysfiles“: Systemdateien werden vor dem Formatieren geprüft; fehlende Dateien werden gemeldet [#35], [#37].
- Die Anzeige `V?.??` beim Check ist **Absicht**: `?.??` ist ein Platzhalter (wie bei CMDs create.sys), damit auch andere/neuere Versionen mit gleichem Namensschema verwendet werden können. Empfohlen sind **GEOS/HD V2.00** und **HDOS V1.92**; andere Versionen (wie beim HD-ROM, empfohlen v2.80) können Nebeneffekte oder Abstürze verursachen [#74], [#75].
- Als Dateiname wird auch **„geoshd v?.??“** statt „geos/hd v?.??“ akzeptiert, weil ein „/“ im Dateinamen auf einer SD-Karte unter Linux problematisch ist [#51].

### 6.3 Medium vorbereiten
Auto-Format, manuelles Formatieren, Verify, neue System Area, neues System-O.S., Initialize Disk, Erase/Wipe → Details in [Kapitel 9](#9-formatieren-initialisieren-verify-wipe).

### 6.4 Partitionen
Anlegen (1541, 1571, 1581, Native, Foreign), freie Partition, Partitionsliste, letzte Partition entfernen, alle löschen (Wipe all) → Details in [Kapitel 8](#8-partitionen-anlegen-löschen-kopieren-foreign-mode).

---

## 7. Menüstruktur

### 7.1 Mockup für v0.03 (40-Zeichen-Bildschirm) [#35]
Kopfzeile: `cbmhdscsi64 v0.03`, Statuszeile `cmd-hd: 12: 5 - load: 11 - free: xx` (HD-Adresse : SCSI-ID, Laufwerk der Systemdateien, freie Blöcke). Inhalt sinngemäß gruppiert:

| Gruppe | Taste → Funktion |
|---|---|
| **Device** | F1 find cmd-hd · F3 new cmd-hd · F5 new scsi-dev · F7 set scsi-dev |
| **Format** | L check sysfiles · V verify sysfiles · F autoformat · M manual format · S new system area · W new system o.s. · E erase disk |
| **Partition** | 4 → 1541 · 7 → auto-1571 · 8 → 1581 · N auto-native · A auto-mode · F free part · R remove part · $ partitions · W wipe all · `+`/`*` Partition +1/+10 |
| **Defaults** | D device address · P partition |
| **Manage** | C enable config · X eject media · H halt device |
| Ende | `<` good bye |

Das Mockup listet einige Buchstaben (z. B. F, W) in mehreren Gruppen; in der Endfassung wurde das Menü leicht geändert [#37], [#41]. Ab v0.03 kam ein eigener Menüpunkt für **Foreign** hinzu [#41]. In **v0.05** wurde „Eject media“ in den Bereich „Device“ verschoben, weil das Menü durch „+Verify“ sonst zu groß geworden wäre; das Menü ist damit laut Autor „voll“ [#70].

### 7.2 Partitionsverzeichnis
- Geplant: Partitionsverzeichnis zusätzlich ins Hauptmenü übernehmen [#33].
- Anzeige mit **Shift+$** seitenweise; ab v0.05 gibt es nach jeder Seite eine Abbruch-/Weiter-Möglichkeit [#69], [#70], [#73].
- Die Partitionsliste ist in reinem BASIC langsam [#45], [#46].

---

## 8. Partitionen: Anlegen, Löschen, Kopieren, Foreign Mode

### 8.1 Anlegen
- Funktioniert auch auf dem **nicht aktiven** SCSI-Laufwerk [#19].
- Unterstützte Typen: 1541, 1571, 1581, Native (Größe änderbar), Foreign (ab v0.03) [#35], [#37], [#36].
- Die Partitionstabelle wird im **Speicher gehalten**; deshalb fühlt sich das Anlegen schneller an als mit HDTOOLS, das die Tabelle jedes Mal neu liest. Nach einem Medienwechsel (ZIP/JAZ) sollte man das SCSI-Gerät neu wählen, damit die Tabelle beim nächsten Partitionsjob neu gelesen wird [#49].
- Beim Anlegen wird der Inhalt der „virtuellen“ Disk ohnehin formatiert [#51].
- Bugfix v0.02: Ein Fehler beim Anlegen führte dazu, dass der JiffyDOS-Befehl **`@$=P`** nur die ersten acht Partitionen anzeigte [#33].
- Partitions-ID: CMD formatiert Partitionen mit der Disk-ID **„HD“**, cbmHDscsi64 nutzte zunächst „01“ – ab v0.03 angepasst (per FORMAT-Befehl ohnehin frei wählbar) [#49].

### 8.2 Löschen
- Nur **von hinten nach vorne** – es kann jeweils die zuletzt angelegte Partition gelöscht werden (Speicherplatz im BASIC-Programm reicht für mehr nicht) [#22], [#26].
- Ältere Partitionen löschen: im Hauptmenü „Enable CMD-HD config mode“ wählen, danach die **CMD HD-TOOLS** starten, den Hinweis auf den Konfigurationsmodus ignorieren und „Delete partition“ nutzen. Danach setzt die CMD-HD die SCSI-ID aber auf #0 zurück („One-way ticket“) [#26].
- Ein komfortables Löschen beliebiger Partitionen würde erfordern, alle später angelegten Daten nach vorne zu verschieben und die Startadressen anzupassen – technisch kein Problem, aber kein Speicher mehr (`?FRE(0)` zeigte nur noch **841 Bytes** frei) [#26].
- Ab v0.03 löscht cbmHDscsi64 wie HDTOOLS.64 nur noch den **Partitionstyp** (statt des gesamten Verzeichniseintrags) – vergleichbar mit dem Löschen einer Datei auf Diskette. HDTOOLS.64 verschiebt zusätzlich den restlichen Datenbereich nach vorne, wodurch eine Wiederherstellung unmöglich wird [#49].
- Das Hilfsprogramm **„hd-partview“** (vom Autor, ca. 20 Jahre alt) auf dem D64 zeigt Partitionen in der Reihenfolge ihrer Anlage – in umgekehrter Reihenfolge kann cbmHDscsi64 sie löschen [#28].
- Umbenennen einer Partition geht direkt mit dem CMD-HD-DOS-Befehl **`@R-P:neuername=altername`** (siehe Handbuch, Abschnitt „Partition commands“) [#92]–[#94].

### 8.3 Kopieren / Backup (separates Programm)
- Prinzip: Über die **„S-C“-Befehle** der CMD-HD (SCSI-Kommandos, bei denen die SCSI-ID angegeben wird) und **SCSI READ/WRITE** werden Daten über den internen **„data-out“-Puffer** der CMD-HD kopiert – es werden keine Daten zum C64 übertragen [#12], [#17], [#19].
- Damit ist Zugriff auf beide Laufwerke am gleichen SCSI-Bus möglich, auch wenn nur eines aktiv ist; theoretisch sogar dateiweise, was wegen der vielen Gerätewechsel aber wenig sinnvoll wäre [#17].
- Ziel ist zunächst Sicherung/Wiederherstellung **einzelner Partitionen** zwischen internem und externem Laufwerk, kein 1:1-Komplettbackup [#15].
- Der **SCSI-Manager** (bisher einziges Programm mit Partitionskopie) benötigt einen C128 mit 64 KB VDC und läuft nicht unter MP3; ein Komplettbackup war dort vorgesehen, wurde aber nie umgesetzt – nur Partitionskopie [#6], [#18].
- **Geschwindigkeit:** Testcode kopierte eine 1581-Partition (SD → ZIP) in knapp **45 s** (mit TC64) [#19]. C=Mac gibt für den SCSI-Manager bei einer Native-Partition (254 Tracks) HD/SD → ZIP ca. **10 min** an [#20]. Hochgerechnet: 3200 × 600 / (255 × 256) ≈ **29,4 s** für 3200 Blöcke → SCSI-Manager also nur ca. **1,5× schneller** [#21].
- Das Backup-Programm war zunächst in BASIC (ähnlich MCOPY von CMD) mit Wiederverwendung der cbmHDscsi64-Module angedacht, evtl. auch als GEOS-Anwendung [#48]; später erwähnt als **cbmSCSIcopy64** [#60], [#80], [#82].

### 8.4 Foreign Mode [#36]–[#39], [#49]
- Wunsch von Jojo: Foreign-Partition mit **65536 Blöcken** zur Datensicherung (bisher nur mit dem „Foreign Creator“ möglich).
- Ab v0.03 eingebaut, Standardgröße **16 MB**, wie Native-Mode änderbar; das Partitionslisting zeigt 65536 Blöcke.
- HDTOOLS.64 kann maximal **FOREIGN = 65280** Blöcke anlegen; cbmHDscsi64 auch **65536**. Damit ließe sich z. B. der Inhalt einer RAMLink auf der CMD-HD ablegen (passendes Programm vorausgesetzt).

---

## 9. Formatieren, Initialisieren, Verify, Wipe

### 9.1 Formatieren
- Funktioniert ohne den im Handbuch beschriebenen „Installation Mode“ [#1].
- Erster funktionierender Stand: SCSI2SD (intern) und Iomega ZIP (extern) [#1].
- **Auto-Format** ruft intern dieselbe Routine „Manuelles Format + Verify“ auf [#54].
- **Manual format menu**: Formatieren lässt sich überspringen; dann werden aber keine defekten Blöcke per SCSI **REASSIGN BLOCKS** markiert (das ist das VERIFY in LLFORMAT) [#15].
- Manuelle Einzelschritte: Format, System Area, Main/System O.S. usw. [#36], [#52].
- Formatieren wird nur genutzt, um sicherzustellen, dass keine Reste eines früheren Systems auf dem Medium sind; bei SD2IEC/SD evtl. wirkungslos [#12].
- **Schreibgeschützte Medien** lassen sich nicht formatieren. Im SCSI-Reference-Manual fand der Autor Hinweise auf ein **Software Write-Protect (SWP)** – noch zu untersuchen [#46], [#49]. C=Mac hob den Schutz später an einem alten Mac auf und formatierte die Disk dort; danach lief sie am C64 [#92].

### 9.2 Initialize Disk (ab v0.04) [#51], [#58]
- Wie Auto-Format, nur **ohne Formatieren**: System-Partition, Partitionstabelle und System-O.S. werden automatisch angelegt.
- Kein Prüfen der Disk (fehlerhafte Sektoren inklusive).
- Formatieren ist eigentlich nicht nötig: Wichtig sind nur System-Partition, Partitionstabelle und System-O.S.; der alte Inhalt ist egal.

### 9.3 Verify (ab v0.05 getrennt) [#70], [#72]
- Manuelles Formatieren und Verify sind zwei getrennte Funktionen, damit man auch ohne Formatieren auf fehlerhafte Sektoren testen kann.
- Bei SD-Karten ist vermutlich jeder Sektor immer „OK“ (so schnell wie es läuft).
- Fix im Re-Upload von v0.05: Beim Verify wurde nicht geprüft, ob ein Medium im Laufwerk liegt.

### 9.4 Wipe / Erase [#8], [#12]
- Die WIPE-Funktion überschreibt den Anfang des Mediums.
- **Achtung:** Bei leeren/neuen (internen) Medien muss die HD in den **Installationsmodus**, sonst blockiert die leere Disk den seriellen Bus, wenn man an der HD einen RESET macht. Getesteter Ablauf: Wipe der internen SD → Reset → HD hängt → Installationsmodus → cbmHDscsi64 → AutoFormat → alles in Ordnung.
- Findet die HD beim Reset Reste eines alten Systems (bei Löschversuchen mit verschiedenen Offsets beobachtet), hängt sie ebenfalls.

### 9.5 Verifizierung gegen die CMD-Originaltools (v0.03) [#48], [#49]
Vorgehen:
1. SD-Karte im SCSI2SD am PC unter Linux mit `dd` gelöscht.
2. Mit **llformat** und **createsys/rewritedos** neu formatiert, mit **HDTOOLS64** Partitionen angelegt, Standard-Adresse und Standard-Partition geändert.
3. Karte mit `dd` ausgelesen.
4. Dasselbe mit cbmHDscsi64 wiederholt; beide Images mit **vbindiff** verglichen.

Gefundene Unterschiede (alle behoben): Partitions-ID „HD“ statt „01“; Löschen nur des Partitionstyps; Standardadresse/-partition an weiteren Stellen im Hardware-Block. **Ergebnis:** Im zweiten Versuch war das von cbmHDscsi64 erzeugte Image **1:1 identisch** mit dem der CMD-Tools.

Weitere Beobachtung: HDTOOLS.64 schreibt das System-O.S. schneller auf Disk [#49]. Möglicherweise wurde HD-TOOLS damals mit **PETSPEED** kompiliert [#46].

### 9.6 Ersteinrichtung SCSI2SD [#11], [#12]
SCSI2SD unter Linux mit den **scsi-utils** (als root) konfigurieren, danach **llformat** und **create.sys** – mit den CMD-Originaltools jedoch inklusive Tastendrücken an der HD.

---

## 10. Entwicklung, Toolchain, Compiler und C128-Kompatibilität

### 10.1 Toolchain [#8], [#10], [#51]
- Quelltext als Textdateien unter Linux mit **Geany** (ASM-Modus als Ersatz für BASIC-Syntax-Highlighting).
- Zusammenführung per **bash-Skript**, Umwandlung mit **petcat** (VICE) in ein BASIC-Programm, Transfer über **SD2IEC** zum C64.
- Systemdateien und cbmHDscsi64 liegen direkt auf der SD-Karte – kein Disk-Image nötig.
- Tipp von Larry: **Visual Studio Code** mit **XC-BASIC**-Erweiterung für Syntax-Highlighting (auch Notepad++); Nelson nutzt ebenfalls VS Code [#10], [#11].
- Der dokumentierte BASIC-Code wurde am 01.03.2020 auf GitLab veröffentlicht (`gitlab.com/mkslack/Area6510/-/tree/master/doc/cbmhdscsi64/modules`) [#27].

### 10.2 Speicherbegrenzung von BASIC
- Unter BASIC ist kein „All-in-One“ möglich; Aufteilung in Formatieren/Partitionieren und separates Kopieren [#8], [#46].
- Nach einigen Aktionen nur noch **841 Bytes** frei (`?FRE(0)`) [#26]; „Speicher am Limit“ [#37].
- GEOS mit dem **VLIR-Format** hätte deutlich mehr Spielraum [#8], [#19].

### 10.3 Geschwindigkeit
- Reines BASIC, bewusst lesbar gehalten; mit TC64v2 brauchbar schnell, bei 1 MHz merklich langsam [#1], [#26], [#66].
- Offizielle Releases bleiben BASIC-Dateien; Beschleunigung in Assembler wäre evtl. in geoHDscsi denkbar [#46], [#60].

### 10.4 Compiler-Versionen (21.03.2020) [#60]–[#68]
- cbmHDscsi64 wurde – wie zuvor cbmSCSIcopy64 – mit **AustroSpeed** (C64) und **Blitz!128** (C128) kompiliert (beide auf einem D64 im Anhang), angepasst an den jeweiligen Rechnertyp. Nur als „Zeitvertreib“, ohne Gewähr.
- Die Zeile mit **`@P0`** (deaktiviert das Parallelkabel bei einer RAMLink) wurde für die Compiler-Version entfernt.
- Tipp (Larry): `@P0` kann bleiben, wenn man **zwei Doppelpunkte** voranstellt (`::@p0`) – der Blitz-Compiler erkennt das als Erweiterung. AustroSpeed meldete trotzdem `?extension in 1210` (Zeile mit `::@P0`).
- Beispiel von Larry: JiffyDOS-Kopierbefehle in BASIC (`::*fi$prg`, `::*fi$seq`, `::*fi$rel`, `::*fi$usr`) im **BPP**-Format (BASIC-Präprozessor), kompiliert mit Plum's Blitz (C64).
- Bei der ursprünglichen BPP-Version braucht es einen Doppelpunkt hinter THEN; die überarbeitete Version auf GitHub (`github.com/cbmbas/bpp`) braucht ihn nicht, verlangt aber bei `IF…GOTO` ein THEN vor dem GOTO und versteht auch `::` und Konstrukte wie `THEN a=b`.
- Für schnelles Kompilieren am PC: Blitz-Version von **tlr** (CSDb-Release 173267) – eine BASIC-Datei mit über 200 Blöcken kompiliert in ca. 1 s.
- darkvision bleibt bei BASIC V2 ohne Compiler [#66].

### 10.5 C128-Kompatibilität
- Auf dem C128 sind bestimmte Variablennamen reserviert: **ER**, **EL**, **DS**, **DS$** (u. a. Fehlerkanal der Floppy). Die Verwendung von `DS` in Zeile **55965** führte nur am C128 zu `?SYNTAX ERROR` (beim Zugriff auf das Laufwerk mit den Systemdateien bzw. „Check System Files“) [#26], [#42], [#43], [#45]. Ab v0.03 angepasst [#49].
- **Funktionstasten:** Im 128er-Modus liefern F-Tasten andere Codes (F3/F5/F7 ohne Funktion). Lösung: vor dem Start
  ```basic
  key 1,chr$(133)
  key 3,chr$(134)
  key 5,chr$(135)
  key 7,chr$(136)
  ```
  Ab v0.04 im Programm eingebaut. Nach Programmende bleiben die F-Tasten umbelegt (F1 ≠ GRAPHIC), bis zum nächsten RESET [#52], [#54], [#56], [#58].
- Ein VDC wird nicht vorausgesetzt [#8].
- Ergebnis: v0.04 lief im 128er-Modus (40/80 Zeichen) inkl. SCPU [#57], [#59], [#69].

---

## 11. Versionshistorie

| Version / Ereignis | Datum | Änderungen | Quelle |
|---|---|---|---|
| Ankündigung (PoC) | 23.02.2020 | Formatieren auf SCSI2SD (intern) und ZIP (extern) funktioniert; noch nicht öffentlich | [#1] |
| Testcode Partitionen | 27.02.2020 | Partitionen anlegen und kopieren (über HD-Puffer); erste GUI | [#19] |
| Quellcode | 01.03.2020 | Dokumentierter BASIC-Code online (GitLab) | [#27] |
| **v0.01** | 02.03.2020 | Erstes D64; nur mit leeren Wechselmedien testen; „hd-partview“ beiliegend | [#28] |
| **v0.02** | 03.03.2020 | Bugfix Partitionsanlage (`@$=P` zeigte nur 8 Partitionen) | [#33] |
| Mockup v0.03 | 06.03.2020 | Neues Menükonzept | [#35] |
| **v0.03** | 11.03.2020 | Neue Menüstruktur, Foreign-Mode, mehr Fehlerabfragen, Prüfung der Systemdateien, C128-Variablen, 1:1-Abgleich mit CMD-Tools (ID „HD“, Löschverhalten, Hardware-Block) | [#37], [#41], [#49] |
| (Entwicklung) | 13.03.2020 | „Initialize disk“ ergänzt; Akzeptanz von „geoshd v?.??“ | [#51] |
| **v0.04** | 14.03.2020 | F-Tasten für C128, „Initialize disk“ | [#58] |
| Compiler-Builds | 21.03.2020 | AustroSpeed64 / Blitz!128, ohne `@P0`-Zeile (inoffiziell) | [#60] |
| **v0.05** | 28.03.2020 | Abbruch bei Partitionsliste, Format und Verify getrennt, Eject unter „Device“; Re-Upload mit Medium-Prüfung beim Verify; Programm im Kern „fertig“ | [#70], [#72] |
| (Entwicklung) | 05.04.2020 | Geplanter Check wie bei cbmSCSIcopy (Warten auf HD-Reset); zwei weitere Änderungen | [#80], [#83] |
| **v0.07** | (Stand Jan. 2024) | Auf Bitbucket als `cbmhdscsi64-0.07.zip` verfügbar | [#85] |

---

## 12. Testberichte, Fehlermeldungen und Hardware-Erfahrungen

### 12.1 Test v0.02 (Jojo, 08.03.2020) [#36]
Setup: 128DCR im 64er-Modus, SCPU aus; LW 8 = CMD-HD (SD, ID 0; intern ID 1 CD-ROM, ID 4 JAZ, ID 5 MO; extern ID 6 ZIP100), LW 9 = RAMLink, LW 10 = SD2IEC (Native) mit den Formatdateien.
- Auswahl des SCSI-Laufwerks, Auto- und manuelles Formatieren (alle Einzeloptionen), Partitionieren in allen Formaten, Löschen der letzten Partition: **ok**.
- Viele gebrauchte ZIP-Disks (teils Mac-formatiert) brachen das Formatieren ab: **SCSI-Fehler 70/03/31**, Blockadresse $00000000, Valid-Bit 0 – auch unter Windows nicht formatierbar.
- MO (ID 5) ließ sich nicht formatieren; mit vorhandenem CMD-System aber partitionieren/löschen. Dieselbe MO-Disk ließ sich in einer anderen CMD-HD mit MO-Laufwerk auf **ID 0** komplett formatieren.
- Fazit: Probleme liegen meist an SCSI-Laufwerksmodellen, DIP-Schaltern, SCSI-1/-2-Befehlsunterschieden, Kabellängen und Terminierung.
- Wünsche: Auto-Format ins Format-Untermenü, Laufwerksauswahl für Systemdateien, DIR-Anzeige, Foreign-Partition. Hinweis: Mit INST/DEL kann man in Eingabefeldern weiter zurückgehen als vorgesehen – normales Verhalten des BASIC-INPUT-Befehls [#37].

### 12.2 Test v0.02 (C=Mac, 09.03.2020) [#45]
- Partitionen erstellen (SCSI2SD und ZIP 250), Partitionsliste, Wechsel des SCSI-Laufwerks: ok.
- Formatieren einer schreibgeschützten ZIP-Disk: fehlgeschlagen – **„Formatting failed; SCSI Status: 70 07 27; Block Address: 00 00 00 00“** (unabhängig von Format 1/2, SCPU, Parallelkabel). Beim manuellen Formatieren wechselte der Bildschirm zu schnell zum Lesen.
- Ursache später bestätigt: aktiver Schreibschutz auf der Disk [#92].

### 12.3 Test v0.02/v0.03 im 128er-Modus (Jojo) [#42], [#52]
- v0.02, 128 MB MO-Disk, Auto-Format bis „New System Area“ ok, dann **„Syntax Error in 55965“** (DS-Variable).
- v0.03, 128/80-Zeichen-Modus, SCPU aus; LW 8 = CMD-HD MO 540 (ID 0, 128-MB-Medium), LW 9 = RAMLink mit Parallelkabel, LW 10 = FD2000: F3/F5/F7 ohne Funktion; Auto-Format hing beim Verify (zweimal); manuelles Formatieren, Partitionieren und Löschen ok. Ursache vermutlich das Zweitsystem (Hitzeprobleme); auf dem Hauptsystem lief alles [#57].
- Hinweis: Die SCPU128 machte bei 20 MHz im Zweitsystem gelegentlich Probleme (evtl. alte RAMLink) [#55].

### 12.4 Test v0.04 (Jojo, 14.03. / 21.–22.03.2020) [#57], [#59], [#69]
| SCSI-ID | Gerät / Medium | Ergebnis |
|---|---|---|
| 0 | SD (1 GB) | Alle Modi, sehr schnell |
| 1 | MO 540 MB (128-MB-Medium) | Kein Modus möglich; mit ID 0 im Zweitsystem alles ok |
| 4 | JAZ 2 GB (1-GB-Medium) | Formatieren nicht möglich (**F=70/02/30**); Initialisieren und alles andere auf werksformatierten Medien ok |
| 5 | DVD-ROM (700-MB-Medium, 512 MB mit CMD-System) | nur lesend |
| 6 | ZIP 100 | Alle Modi |

- F-Tasten im 128er-Modus, Initialisieren von SD und JAZ: ok.
- Beobachtung: Bei MO-Medien scheint die SCSI-ID versteckt auf dem Medium gespeichert zu werden (interner Schreibschutz) – ein mit ID 0 formatiertes Medium ist in einem MO-Laufwerk mit ID 1 nur noch lesbar (nur mit 128-MB-Medium getestet).
- Auch ältere Formatierprogramme scheiterten in diesen Fällen.

### 12.5 Test v0.05 [#73], [#74]
- Verify auf MO (ID 1, formatiertes Medium) fehlerfrei; Abbruch in der DIR-Anzeige funktioniert.
- Larry (Thunderdrive, JAZ 1 GB, C64C + Turbo Chameleon V1): „All System Files OK“, Versionsanzeige `V?.??` (gewollt, siehe 6.2).

### 12.6 Betrieb ohne serielles Kabel / Geräteadresse (April 2020) [#76]–[#83]
- Nur Parallelkabel (RAMLink): HD als LW 8, RL als LW 9, interne 1571 als LW 11.
- Mit Zeile 1210 (`@P0`) → „**No CMD HD FOUND – EXITING NOW**“; ohne Zeile 1210 → Partition wird angelegt/gelöscht, danach aber „**?DEVICE NOT PRESENT ERROR in 48320**“.
- Ursache: An dieser Stelle wird die CMD-HD auf das neue SCSI-Gerät umgestellt und dabei auf die **Standard-Adresse** zurückgesetzt. Hatte die HD vorher eine andere Adresse (SWAP-8/9 gedrückt oder von GEOS umgestellt), ist der Fehler die Folge. Nach einem RESET der HD funktionierte es.
- Das Programm zeigt dazu eigentlich eine Warnung (Zeilen 50181–50186): Die CMD-HD solle ihre eigene Standard-Adresse nutzen; SWAP-8/9 oder von Fremdprogrammen gesetzte Adressen könnten Probleme verursachen.
- Bei cbmHDscsi64 muss die **Adresse #30 (Konfigurationsmodus)** erlaubt sein, sonst hängt sich die CMD-HD bei nicht initialisierter Disk auf; dann muss man den Konfigurationsmodus einschalten. Bei cbmSCSIcopy kann auf die Adresse getestet werden.
- **Empfehlung des Autors:** Vorher RESET an der HD (außer bei nicht initialisierter Disk) und das **serielle Kabel** anschließen [#62], [#83].

### 12.7 ZIP-Disks und Datenverlust (2024) [#89], [#92]
- C=Mac fand leere Partitionen auf älteren ZIP-Disks, die Daten enthalten müssten (Frage, ob ZIP-Disks mit der Zeit Inhalt verlieren – unbeantwortet).
- Ein in einem Netz-Zitat (nach c't 6/98) beschriebener Hardware-Trick zum Umgehen des ZIP-Schreibschutzes nutzt den Notauswurf bei abgeschaltetem Laufwerk; laut ZIP-Anleitung darf der Notauswurf unter Strom nicht betätigt werden (Beschädigungsgefahr) – auf eigene Gefahr.

---

## 13. Bekannte Einschränkungen, Hinweise und Tipps

1. **Testphase:** Anfangs nur mit leeren Wechselmedien bzw. mit Backup testen – bei Programmfehlern droht der Verlust aller Partitionen [#28], [#49].
2. **Installationsmodus nötig** nur bei unformatiertem/leerem internem Laufwerk nach dem ersten Einschalten bzw. nach Wipe [#8], [#19].
3. **Nicht hot-plug-fähig:** Nach jedem Medienwechsel das SCSI-Gerät neu wählen/aktivieren [#49].
4. **Partitionen nur von hinten löschen** [#26].
5. **Kein Kopieren/Backup** in cbmHDscsi64 – dafür separates Programm (cbmSCSIcopy64) [#46], [#60].
6. **Standard-Geräteadresse** nur bei aktivem SCSI-Gerät #0 änderbar [#22], [#26].
7. **Schreibgeschützte Medien** (ZIP-Schutz, SWP) können nicht formatiert werden [#46], [#49], [#92].
8. **RAMLink-Parallelkabel** war früh als mögliches Problem notiert; empfohlen ist zusätzlich das serielle Kabel [#1], [#62], [#83].
9. **Geräteadresse vor dem Start zurücksetzen** (RESET an der HD; kein SWAP-8/9, keine GEOS-Adresse) [#78], [#81], [#83].
10. **Empfohlene Systemversionen:** HDOS V1.92, GEOS/HD V2.00, HD-ROM v2.80 [#75].
11. **C128:** reservierte Variablen (ER, EL, DS, DS$) beachten; F-Tasten werden umbelegt [#43], [#58].
12. **Kapazität:** max. ca. 8 GB pro Medium (3-Byte-Blockadressen) [#86]; max. 55 Geräte in der Hardware-Liste [#86], [#88].
13. **Partition umbenennen:** `@R-P:neu=alt` [#94].

---

## 14. Quellenverzeichnis

**Thread-Seiten:**
- Seite 1 (#1–#20): <https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&pageNo=1>
- Seite 2 (#21–#40): <https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&pageNo=2>
- Seite 3 (#41–#60): <https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&pageNo=3>
- Seite 4 (#61–#80): <https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&pageNo=4>
- Seite 5 (#81–#94): <https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&pageNo=5>

**Einzelbeiträge** (Permalink-Schema: `https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=<ID>#post<ID>`; Zeiten in MEZ/MESZ):

| # | Post-ID | Autor | Datum | Thema |
|---|---|---|---|---|
| 1 | [1488476](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1488476#post1488476) | darkvision | 23.02.2020 02:40 | Projektvorstellung |
| 2 | [1488559](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1488559#post1488559) | OliverW. | 23.02.2020 11:23 | Bilderlinks |
| 3 | [1488564](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1488564#post1488564) | darkvision | 23.02.2020 11:35 | Bilder neu angehängt |
| 4 | [1488595](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1488595#post1488595) | Jojo | 23.02.2020 12:33 | Probleme bisheriger Tools |
| 5 | [1488702](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1488702#post1488702) | skern | 23.02.2020 16:33 | Angebot Mithilfe |
| 6 | [1488720](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1488720#post1488720) | C=Mac | 23.02.2020 17:06 | SCSI-Manager (C128/VDC) |
| 7 | [1488754](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1488754#post1488754) | Larry | 23.02.2020 18:51 | Wunsch: nicht nur GEOS |
| 8 | [1488814](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1488814#post1488814) | darkvision | 23.02.2020 20:26 | WIPE, BASIC ohne POKE/PEEK/SYS, Toolchain |
| 9 | [1488860](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1488860#post1488860) | skern | 23.02.2020 21:35 | Fragen zu Formatieren/Speichermap |
| 10 | [1488861](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1488861#post1488861) | Larry | 23.02.2020 21:36 | VS Code / XC-BASIC |
| 11 | [1488866](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1488866#post1488866) | Nelson | 23.02.2020 21:46 | SCSI2SD-Umbau |
| 12 | [1488871](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1488871#post1488871) | darkvision | 23.02.2020 21:58 | Formatieren, S-C-Befehle, Speichermap |
| 13 | [1489352](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1489352#post1489352) | C=Mac | 24.02.2020 21:13 | VDC-Kommentar |
| 14 | [1489390](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1489390#post1489390) | skern | 24.02.2020 23:09 | Gerätetabellen-Frage |
| 15 | [1489436](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1489436#post1489436) | darkvision | 25.02.2020 07:36 | System Area, ADD DRIVE vs. Gerätewechsel |
| 16 | [1490130](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1490130#post1490130) | skern | 26.02.2020 21:05 | Feste Partitionen in HD0 |
| 17 | [1490161](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1490161#post1490161) | darkvision | 26.02.2020 22:21 | Eigene Partitionstabellen, S-C-Kopie |
| 18 | [1490466](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1490466#post1490466) | C=Mac | 27.02.2020 21:25 | SCSI-Manager: nur Partitionskopie |
| 19 | [1490468](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1490468#post1490468) | darkvision | 27.02.2020 21:27 | Status: Partitionen anlegen/kopieren |
| 20 | [1490475](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1490475#post1490475) | C=Mac | 27.02.2020 21:44 | SCSI-Manager ca. 10 min |
| 21 | [1490482](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1490482#post1490482) | darkvision | 27.02.2020 21:54 | Geschwindigkeitsvergleich |
| 22 | [1491539](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1491539#post1491539) | darkvision | 01.03.2020 15:36 | Standard-ID / -Adresse / -Partition |
| 23 | [1491545](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1491545#post1491545) | Larry | 01.03.2020 15:51 | Interne HD = ID 0 |
| 24 | [1491557](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1491557#post1491557) | Nelson | 01.03.2020 16:10 | Standard-Konfiguration |
| 25 | [1491648](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1491648#post1491648) | Jojo | 01.03.2020 18:46 | SCSI-ID-Belegung |
| 26 | [1491687](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1491687#post1491687) | darkvision | 01.03.2020 19:54 | Partition löschen, 841 Bytes, C128 |
| 27 | [1491782](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1491782#post1491782) | darkvision | 01.03.2020 23:44 | Quellcode online |
| 28 | [1492061](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1492061#post1492061) | darkvision | 02.03.2020 21:01 | v0.01, Systemdateien, hd-partview |
| 29 | [1492095](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1492095#post1492095) | Jojo | 02.03.2020 22:18 | Dank |
| 30 | [1492097](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1492097#post1492097) | C=Mac | 02.03.2020 22:21 | Original-ROM / ID 0, Mod-ROM |
| 31 | [1492101](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1492101#post1492101) | darkvision | 02.03.2020 22:42 | Custom-ROM-Auswirkung |
| 32 | [1492104](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1492104#post1492104) | C=Mac | 02.03.2020 22:45 | Original-ROM nutzt ID 0 |
| 33 | [1492165](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1492165#post1492165) | darkvision | 03.03.2020 08:27 | v0.02 |
| 34 | [1493663](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1493663#post1493663) | Jojo | 06.03.2020 20:39 | Test angekündigt |
| 35 | [1493680](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1493680#post1493680) | darkvision | 06.03.2020 20:55 | Menü-Mockup v0.03, F5/F7 |
| 36 | [1494483](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1494483#post1494483) | Jojo | 08.03.2020 17:48 | Testbericht v0.02 |
| 37 | [1494508](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1494508#post1494508) | darkvision | 08.03.2020 18:30 | Statuszeile, Foreign-Mode |
| 38 | [1494545](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1494545#post1494545) | Jojo | 08.03.2020 19:38 | 65536 Blöcke / Foreign Creator |
| 39 | [1494548](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1494548#post1494548) | darkvision | 08.03.2020 19:51 | 65536 bestätigt |
| 40 | [1494624](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1494624#post1494624) | Jojo | 08.03.2020 22:21 | Lob Menü |
| 41 | [1494634](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1494634#post1494634) | darkvision | 08.03.2020 22:39 | Neues Menü (Bild) |
| 42 | [1495083](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1495083#post1495083) | Jojo | 09.03.2020 21:04 | Syntax Error 55965 (C128) |
| 43 | [1495087](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1495087#post1495087) | darkvision | 09.03.2020 21:18 | Reservierte Variablen C128 |
| 44 | [1495089](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1495089#post1495089) | Jojo | 09.03.2020 21:23 | Dank |
| 45 | [1495126](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1495126#post1495126) | C=Mac | 09.03.2020 22:15 | Testbericht, SCSI 70 07 27 |
| 46 | [1495136](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1495136#post1495136) | darkvision | 09.03.2020 22:35 | Schreibschutz, kein Kopieren im Programm |
| 47 | [1495146](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1495146#post1495146) | C=Mac | 09.03.2020 23:07 | Backup-Programm-Frage |
| 48 | [1495545](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1495545#post1495545) | darkvision | 10.03.2020 21:58 | Backup-Pläne, Image-Vergleich geplant |
| 49 | [1495925](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1495925#post1495925) | darkvision | 11.03.2020 21:10 | v0.03, 1:1-Vergleich, SWP, Hot-Plug |
| 50 | [1496305](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1496305#post1496305) | Jojo | 12.03.2020 21:43 | Test angekündigt |
| 51 | [1496714](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1496714#post1496714) | darkvision | 13.03.2020 22:55 | Initialize disk, geoshd-Dateiname |
| 52 | [1496720](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1496720#post1496720) | Jojo | 13.03.2020 23:22 | Test v0.03 im 128er-Modus |
| 53 | [1496724](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1496724#post1496724) | Jojo | 13.03.2020 23:42 | Arbeitsweise mit SD2IEC |
| 54 | [1496726](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1496726#post1496726) | darkvision | 13.03.2020 23:49 | F-Tasten, AutoFormat-Routine |
| 55 | [1496728](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1496728#post1496728) | Jojo | 13.03.2020 23:58 | SCPU128-Probleme |
| 56 | [1496731](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1496731#post1496731) | darkvision | 14.03.2020 00:14 | KEY-Befehle für C128 |
| 57 | [1496875](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1496875#post1496875) | Jojo | 14.03.2020 13:52 | Läuft im 128/80-Modus |
| 58 | [1496915](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1496915#post1496915) | darkvision | 14.03.2020 16:03 | v0.04 |
| 59 | [1496968](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1496968#post1496968) | Jojo | 14.03.2020 18:32 | Test v0.04 |
| 60 | [1499655](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1499655#post1499655) | darkvision | 21.03.2020 19:43 | Compiler-Versionen |
| 61 | [1499659](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1499659#post1499659) | Larry | 21.03.2020 19:54 | `::@p0` für Blitz |
| 62 | [1499660](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1499660#post1499660) | darkvision | 21.03.2020 19:57 | AustroSpeed `?extension in 1210` |
| 63 | [1499678](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1499678#post1499678) | Larry | 21.03.2020 20:45 | JiffyDOS in BPP |
| 64 | [1499680](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1499680#post1499680) | darkvision | 21.03.2020 20:53 | `if…then: ::@p0:` |
| 65 | [1499686](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1499686#post1499686) | Larry | 21.03.2020 21:15 | BPP-Bugfix-Version |
| 66 | [1499689](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1499689#post1499689) | darkvision | 21.03.2020 21:25 | Bleibt bei BASIC V2 |
| 67 | [1499692](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1499692#post1499692) | Larry | 21.03.2020 21:32 | Blitz-Version von tlr |
| 68 | [1499694](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1499694#post1499694) | darkvision | 21.03.2020 21:39 | Build getestet |
| 69 | [1500005](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1500005#post1500005) | Jojo | 22.03.2020 14:57 | Test v0.04 je SCSI-Gerät |
| 70 | [1502379](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1502379#post1502379) | darkvision | 28.03.2020 08:05 | v0.05 |
| 71 | [1502383](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1502383#post1502383) | Jojo | 28.03.2020 08:25 | – |
| 72 | [1502388](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1502388#post1502388) | darkvision | 28.03.2020 08:54 | v0.05 Re-Upload, „fertig“ |
| 73 | [1502926](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1502926#post1502926) | Jojo | 29.03.2020 13:06 | Test v0.05 |
| 74 | [1504535](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1504535#post1504535) | Larry | 02.04.2020 11:57 | Versionsanzeige V?.?? |
| 75 | [1504581](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1504581#post1504581) | darkvision | 02.04.2020 13:20 | Platzhalter, empfohlene Versionen |
| 76 | [1505930](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1505930#post1505930) | Jojo | 05.04.2020 16:46 | Ohne serielles Kabel |
| 77 | [1505933](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1505933#post1505933) | Jojo | 05.04.2020 16:49 | Version 28.03.20 |
| 78 | [1505952](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1505952#post1505952) | darkvision | 05.04.2020 17:28 | Ursache Fehler 48320 |
| 79 | [1505960](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1505960#post1505960) | Jojo | 05.04.2020 17:44 | Reset löst Problem |
| 80 | [1505961](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1505961#post1505961) | darkvision | 05.04.2020 17:46 | Check wie bei cbmSCSIcopy |
| 81 | [1505974](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1505974#post1505974) | darkvision | 05.04.2020 18:07 | Warnmeldung Zeilen 50181–50186 |
| 82 | [1505990](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1505990#post1505990) | Jojo | 05.04.2020 18:27 | Warnung nicht gesehen |
| 83 | [1505994](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=1505994#post1505994) | darkvision | 05.04.2020 18:38 | Adresse #30, Empfehlungen |
| 84 | [2093999](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=2093999#post2093999) | ZAK256 | 17.01.2024 22:31 | Frage Speicherkarte |
| 85 | [2094018](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=2094018#post2094018) | Jojo | 17.01.2024 23:42 | Link v0.07 (Bitbucket) |
| 86 | [2094075](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=2094075#post2094075) | darkvision | 18.01.2024 07:08 | **Vollständige Media Map V1.02** |
| 87 | [2094695](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=2094695#post2094695) | ZAK256 | 19.01.2024 13:53 | 55 vs. 56 Geräte |
| 88 | [2094705](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=2094705#post2094705) | darkvision | 19.01.2024 14:21 | Erklärung 55 Geräte, AddDrive.bas |
| 89 | [2115094](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=2115094#post2115094) | C=Mac | 04.03.2024 23:25 | GEOS-Variante? ZIP-Datenverlust |
| 90 | [2115141](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=2115141#post2115141) | darkvision | 05.03.2024 08:28 | Keine GEOS-Version, geoHDscsi |
| 91 | [2115517](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=2115517#post2115517) | C=Mac | 05.03.2024 22:24 | Dank |
| 92 | [2117249](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=2117249#post2117249) | C=Mac | 10.03.2024 20:26 | ZIP-Schreibschutz, Partition umbenennen? |
| 93 | [2117328](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=2117328#post2117328) | darkvision | 11.03.2024 06:52 | Verweis aufs Handbuch |
| 94 | [2118987](https://www.forum64.de/index.php?thread/99721-wip-cbmhdscsi64-neues-management-utility-f%C3%BCr-cmd-hd/&postID=2118987#post2118987) | C=Mac | 14.03.2024 20:40 | `@R-P:neu=alt` |

**Externe Links aus dem Thread:**
- Media Map (GitLab, laut Autor nicht mehr verfügbar): <https://gitlab.com/mkslack/Area6510/-/blob/master/doc/cbmhdscsi64/reference/cmd-hd-media-map.txt> [#1], [#86]
- Dokumentierter BASIC-Quellcode (GitLab): <https://gitlab.com/mkslack/Area6510/-/tree/master/doc%2Fcbmhdscsi64%2Fmodules> [#27]
- Releases (GitLab): <https://gitlab.com/mkslack/Area6510/-/tree/master/releases/cbmHDscsi64> [#28], [#33], [#49], [#58], [#70]
- Area6510-Repository (Bitbucket): <https://bitbucket.org/mkgit64/area6510> [#90]
- cbmHDscsi64 v0.07 (Bitbucket): <https://bitbucket.org/mkgit64/area6510/src/master/releases/cbmhdscsi64-0.07.zip> [#85]
- BPP (BASIC-Präprozessor, Bugfix-Fork): <https://github.com/cbmbas/bpp> [#65]
- Blitz-Compiler-Version von tlr (CSDb): <https://csdb.dk/release/?id=173267> [#67]

> **Nicht erfasst:** Bildanhänge (Screenshots, Menübilder) und D64-Dateianhänge der Beiträge – sie sind nur im Forum einsehbar (z. B. [#1], [#3], [#19], [#41], [#52], [#60]).
