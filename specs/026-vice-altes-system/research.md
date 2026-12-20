# Research: Altes System unter neuem System (Spec 026)

Vorversuch am 16.12.2026 mit VICE 3.9, HD-System-Disk (`create sys` v1.12, `rewrite dos` v1.10, HD-DOS 1.92) und gepatchtem HD-Tools 1.12. Skript und Abbilder lagen nur im Scratchpad, die Bausteine stammen aus `tools/vice_testdata/` (`install_dos`, `enter_config_mode`, `create_partition`, `read_partition_dir`).

## R1 – Zweites `create sys` braucht den Installationsmodus

- Auf einer installierten HD bricht `create sys` im normalen Betrieb nach RETURN mit `?DEVICE NOT PRESENT ERROR IN 2060` ab: Es spricht Gerät 30 an (`dv=30`, Zeile 1270), das es nur im Installationsmodus gibt. Der Text verlangt „HOLD DOWN 'SWAP 8' & 'SWAP 9' WHILE YOU PRESS AND RELEASE 'RESET'“.
- VICE 3.9 bietet dafür im Menü der Laufwerksanzeige den Eintrag **„Reset drive #8 to Installation Mode“**, direkt unter „Reset drive #8 to Configuration Mode“ (bei Fenstergröße 800×700 ca. 27 Pixel tiefer: (185, 562) statt (185, 535)). Danach läuft `create sys` wie auf einer leeren Platte: gleiche Bildschirme, Startblock-Auswahl mit `+`/`-`, bei Startblock > 0 die Frage „CLEAR AREA BELOW SYSTEM?“.
- Wie beim Konfigurationsmodus öffnet der Klick das Menü gelegentlich nicht (1 von 4 Versuchen); die Wiederholung aus `click_config_mode` (`_wait_menu_open`) hilft.

## R2 – Mit `Y` bleibt kein altes System übrig

`create sys` bei 4096 mit `Y` nullt die Blöcke 0 bis 4095 (Zeilen 1430–1440: `for bh=0 to so-1`, je 256 Blöcke) und installiert sauber. Danach steht nur die Signatur bei X = 4096 in der Datei. Für zwei Systeme taugt dieser Weg also nicht.

## R3 – Mit `N` scheitert die Neuinstallation

Ablauf mit `N` (alt: System bei 384 mit Partition ALT):

1. `create sys` schreibt die neue Gerätetabelle samt Signatur in Block 4098 (X = 4096, Konfigurationsblock).
2. Die Partitionstabelle schreibt es mit den DOS-Befehlen `P-H`, `P-N`, `P-P`, `P-W` über Gerät 30. Diese Befehle landen in der Partitionstabelle des **alten** Systems (Block 512 = 384 + 128): Eintrag 0 SYSTEM bekommt Start 4096, Eintrag 1 ALT wird genullt.
3. `rewrite dos` bricht beim Schreiben des Systemkopfs mit `WRITE ERROR 4` ab.

Zweimal wiederholt, gleiches Ergebnis. Das Abbild ist danach inkonsistent: Signaturen bei 384 und 4096, die Tabelle des alten Systems zeigt auf das neue System. `$=P` liefert nichts (HD-DOS bootet nicht sinnvoll). Die Anwendung zeigt X = 384, 0 Partitionen und den Hinweis „Eintrag 0: Systempartition verworfen – Die Systempartition beginnt nicht am Anfang der CMD-HD.“; das passt.

**Folgerung**: Die HD im Installationsmodus arbeitet mit dem System, das sie beim Start gefunden hat, also dem alten bei 384. Mit `create sys` allein lässt sich kein brauchbares zweites System über einem alten anlegen.

## R4 – HD-DOS benutzt die niedrigste Signatur

Gegentest mit einem zusammengesetzten Abbild: Blöcke 0–4095 aus dem alten Abbild (System bei 384, Partition ALT), ab Block 4096 aus einem sauber mit `Y` gebauten Abbild (System bei 4096, Partition NEU). Ergebnis nach VICE-Start:

- `73, CMD HD DOS V1.92`, `$=P` listet `0 SYSTEM`, `1 ALT` → HD-DOS bootet das **untere** System.
- VICE schreibt beim Start nichts ins Abbild (byte-gleich).
- Die Anwendung findet X = 384 und dieselben Partitionen (SYSTEM 384/144, ALT 528/128).

**Folgerung**: Die Signatursuche der Anwendung (erste Signatur von X = 0 aufwärts) verhält sich wie das Boot-ROM. Der befürchtete Fehler besteht nicht; FR-009 ist ohne Änderung erfüllt. Das obere System wird von HD-DOS nicht benutzt.

## R5 – Folgen für das Feature

- Ein Szenario „altes System unter neuem“ kann nicht allein mit `create sys` entstehen. Möglich sind: (a) das Werkzeug setzt das Abbild aus zwei Installationen zusammen, die Sollwerte liefert weiterhin `$=P` (R4 zeigt, dass VICE das Abbild nicht verändert); (b) das Szenario hält den gescheiterten Ablauf mit `N` fest (R3) als Beispiel einer abgebrochenen Neuinstallation.
- Offene Entscheidung für die Anwendung: ob sie weitere Signaturen oberhalb der gewählten erwähnt (die Suche bricht heute bei der ersten ab und sieht X = 4096 nicht).

---

# Phase 0: Entscheidungen für den Plan

## D1 – Szenarioformat: `[[install]]` mit `install_mode`

- **Decision**: Neue Tabellenliste `[[install]]` mit genau zwei Einträgen und ein Pflichtschlüssel `install_mode = "compose" | "reinstall"` auf oberster Ebene. Jede Installation hat `start_block` und eigene `[[install.partition]]` bzw. `[[install.step]]`. Nur bei `reinstall` hat die zweite Installation `clear_below` (Vorgabe `true`) und optional `expect_error` (z. B. `"WRITE ERROR 4"`), dann ohne eigene Partitionen. `[[install]]` schließt `start_block`, `[[partition]]`, `[[step]]` und `[[drive]]` auf oberster Ebene aus.
- **Rationale**: Bestehende Szenarien bleiben unverändert (FR-004). Zwei Installationen decken beide Szenarien ab; eine allgemeine Liste für N Installationen braucht kein Szenario (YAGNI). Mit LUNs wird nicht kombiniert (Annahme der Spec).
- **Alternatives considered**: `start_block` als Liste (keine eigenen Partitionen je Installation möglich); zwei getrennte Szenariodateien, die ein drittes zusammensetzt (Abhängigkeiten zwischen Szenarien, `--all`-Reihenfolge).

## D2 – Zusammensetzen (`compose`)

- **Decision**: Jede Installation wird wie ein heutiges Szenario auf einer eigenen leeren Rohdatei gebaut (Installation, Partitionen per HD-Tools). Danach prüft das Werkzeug mit `evaluate`, dass alle Partitionen der unteren Installation unterhalb des Startblocks der oberen enden, und schreibt das Ergebnis: Bytes `0 … X_oben·512` aus der unteren Datei, der Rest aus der oberen. `$=P` und der Laufwerksstatus werden danach mit frischem VICE vom zusammengesetzten Abbild geholt (FR-003b).
- **Rationale**: Vorversuch R4: Das Abbild ist für HD-DOS gültig, und VICE verändert es nicht. Die Prüfung der Lage verhindert, dass eine untere Partition abgeschnitten wird.
- **Alternatives considered**: Bytes des alten Systems in die fertige obere Datei kopieren (gleiches Ergebnis, aber schwerer zu prüfen); synthetisches Fixture (kein `$=P`-Orakel).

## D3 – Neuinstallation (`reinstall`) und Installationsmodus

- **Decision**: Neue Funktion `click_install_mode` (wie `click_config_mode`, mit Menüprüfung und höchstens drei Klicks) und neuer Klickpunkt `[click] install_item`, Vorgabe (185, 562). `install_dos` bekommt `clear_below: bool = True` und `expect_error: str | None = None`: Es wartet auf „PRESS RESET ON HD“ oder „WRITE ERROR“. Kommt ein anderes Ende als erwartet, bricht der Bau mit Bildschirm in der Diagnose ab.
- **Rationale**: R1 (Gerät 30 nur im Installationsmodus) und R3 (Abbruch ist reproduzierbar). Bei `start_block = 0` fragt `create sys` nicht nach dem Löschen, deshalb ist `clear_below` nur bei Startblock > 0 erlaubt.
- **Alternatives considered**: Konfigurationsmodus (reicht nicht, R1); den Fehler nur protokollieren statt prüfen (verdeckt Änderungen im Verhalten).

## D4 – Signatursuche bis zum Dateiende

- **Decision**: `find_cmd_hd_signature` prüft alle Stellen X bis zum Dateiende. Gewählt wird weiter die erste Signatur, `CmdHdSearchResult` bekommt `further_x_blocks: tuple[int, ...]`. `signature_candidates(file_size)` liefert immer alle Stellen; der Parameter `found_x` entfällt.
- **Rationale**: FR-009 (R4: HD-DOS nimmt die niedrigste) und FR-011. Aufwand: höchstens 32 768 Lesezugriffe zu 16 Byte (bei 2 GiB), bei 32 MiB 512; das ist vernachlässigbar.
- **Alternatives considered**: nur bis Startblock 32640 suchen, dem höchsten Wert von `create sys` (eine Kopie weiter hinten, z. B. aus einer anderen Quelle, bliebe unbemerkt); `found_x` behalten (verwirrend, weil es nicht mehr das Ende der Suche ist).

## D5 – Hinweis in Ansicht und Log

- **Decision**:
  - Ansicht: Die weitere Signatur wird als `DiskNote` an der DHD-Datei (ID 0/LUN 0) gezeigt, `kind = "further_signature"`, `warning = True`, Kurztext „weitere Signatur“, Detail „Weitere CMD-HD-Signatur bei X = 4096 (Datei $2005F0); HD-DOS benutzt sie nicht, es nimmt die erste ab X = 0.“ Dafür bekommt `build_disk_layouts` einen optionalen Parameter `further_signatures`.
  - Analyse-Log: Im Schritt „CMD-HD-Signatur suchen“ folgt auf den Treffer für jede weitere Signatur ein Eintrag der Stufe Hinweis. Die Stellen ohne Signatur dahinter werden zu einem Info-Eintrag zusammengefasst („Stellen X = … bis X = … geprüft – keine weitere Signatur.“). Das Ergebnis des Schritts nennt die Zahl der weiteren Signaturen.
  - Der `DiskNote` erscheint wie jeder andere als „Datenträger 0: …“ im Log; der Abdeckungstest greift damit ohne neue Regel. Neuer Glossarbegriff „weitere Signatur“.
- **Rationale**: Das ist der vorhandene Weg für Hinweise an einem Datenträger, mit Tooltip, „⚠“ und Abdeckungsregel. Die DevBlock-Ansicht beschreibt nur den gewählten Konfigurationsblock.
- **Alternatives considered**: eigenes Feld in der DevBlock-Ansicht (neue Abdeckungsregel nötig, wirkt wie ein Feld des Blocks); nur Log (laut Klärung abgelehnt).

## D6 – Scrubben mehrerer Systeme

- **Decision**: `keep_list` behält zusätzlich für jede weitere Signatur deren Konfigurationsblock und die Sektoren ihrer Partitionstabelle (gelesen mit `read_partition_table` ab dieser Stelle X). Genullt wird von 0 bis zum Ende des **obersten** Systems. Das Ende eines Systems ist das Ende seiner Systempartition oder, wenn keine gültige gefunden wird (abgebrochene Installation), X + 144 Blöcke (`create sys` legt die Systempartition immer mit 144 Blöcken an, Zeile 1660 `sl=144`). Gibt es gar keine gültige Systempartition, nimmt das Scrubben ebenfalls X + 144, statt wie bisher abzubrechen. `Evaluation` bekommt `further_x_blocks`, damit der Vergleich vor/nach dem Scrubben ihn umfasst.
- **Rationale**: FR-006 und keine Reste von HD-DOS-Code im Repo (Lizenzpunkt in `docs/OFFENE_PUNKTE.md`). Bei `neuinstallation_abgebrochen` gibt es keine gültige Systempartition (R3).
- **Alternatives considered**: oberes System ganz nullen (der Vergleich der Auswertung scheitert, weil die Signatur fehlt); ganze Datei nullen außer den Strukturen (ändert alle bisherigen Abbilder, verletzt `UNVERÄNDERT`).

## D7 – Sollwerte bei abgebrochener Installation

- **Decision**: Für das Abholen der Sollwerte gilt: Liefert `$=P` keine Liste, oder antwortet der Laufwerksstatus nicht wie gewohnt, wird das als Ergebnis festgehalten (`c64.partitions = []`, Status so wie gelesen) statt als Fehler. Erlaubt ist das nur bei Szenarien mit `expect_error`. Das genaue Verhalten von `drive_status` und `read_partition_dir` auf diesem Abbild klärt die erste Aufgabe der Umsetzung (im Vorversuch kam keine Statuszeile).
- **Rationale**: FR-003b. Ein Szenario ohne erwarteten Fehler soll weiter scheitern, wenn HD-DOS nicht antwortet.

## D8 – `start_max`

- **Decision**: Reine Szenariodatei mit `start_block = 32640`, 32 MiB und zwei kleinen Partitionen. Die Prüfregel (Startblock + 2048 ≤ Plattenblöcke) erlaubt das bereits.
- **Rationale**: FR-008. `create sys` braucht dafür 252 Tastendrücke auf `+` (je ca. 0,1–0,2 s), das ist unkritisch.

### Nachtrag D7 (T003, 16.12.2026)

Auf dem abgebrochenen Abbild aus R3 antwortet die HD nach dem VICE-Start gar nicht. `drive_status` (`OPEN15,8,15:INPUT#15,…`) hängt, der C64 bleibt bei `RUN` stehen und meldet auch nach 30 s weder Status noch `?DEVICE NOT PRESENT`, der Bus ist blockiert. `read_partition_dir` kommt danach nicht mehr zum Zug. VICE verändert das Abbild dabei nicht (byte-gleich).

**Entscheidung**: Bei Szenarien mit `expect_error` fragt `build.py` nur den Laufwerksstatus ab, mit kurzer Wartezeit (10 s). Bleibt er aus, schreibt es `c64.drive_status = "keine Antwort"` und `c64.partitions = []` und liest `$=P` nicht. Antwortet die HD doch, werden Status und `$=P` wie bisher gelesen. Die Prüfung `missing_or_extra` entfällt bei „keine Antwort“, weil die Anwendung dann zu Recht keine Partitionen zeigt (Systempartition verworfen) und HD-DOS keine liefert. Ohne `expect_error` bleibt eine fehlende Antwort ein Fehler.

## Nachtrag Umsetzung (16.12.2026)

### Läufe mit VICE (T027, T029, T031)

| Szenario | Ergebnis | Dauer |
|---|---|---|
| `altes_system` (zwei Installationen, zusammengesetzt) | erster Lauf OK, zweiter `UNVERÄNDERT` | 241 s |
| `neuinstallation_abgebrochen` | erster Lauf OK (`WRITE ERROR 4` wie erwartet, Laufwerk antwortet nicht), zweiter `UNVERÄNDERT` | 67 s |
| `start_max` | erster Lauf OK, zweiter `UNVERÄNDERT`; Einstellen des Startblocks 32640 und Installation 53 s | 66 s |
| `leer` (Kontrolle) | `UNVERÄNDERT` | 178 s |
| `geloescht` (Kontrolle) | `UNVERÄNDERT` | 409 s |

Die neuen Abbilder sind gepackt je ca. 5 KB groß.

### Messwerte (T035)

- Testsuite: 802 Tests grün in 31 s, vorher 708 Tests in 21,4 s (T004). Das sind 9,7 s mehr und liegt knapp unter der Grenze von 10 s (SC-005). Der Zuwachs kommt vor allem von den neuen Werkzeug- und Abbildtests und von der vollständigen Signatursuche bei jedem Öffnen.
- Signatursuche auf `gross` (256 MiB): 3–7 ms statt 0,2–0,3 ms, weit unter dem Budget von 0,1 s.

### Abweichungen vom Plan

- **Signatursuche über `mmap`**: Die erste Fassung las jede Stelle einzeln und machte die Testsuite um 8 s langsamer (vor allem der Byte-Durchlauf der Mutationstests). Die Suche bildet die Datei jetzt mit `mmap` ab und prüft nur die Stellen X·512+$5F0.
- **Zusammenfassung im Log**: Der Info-Eintrag fasst alle Stellen hinter dem Treffer zusammen („Stellen X = a bis X = b (n Stellen) hinter dem Treffer geprüft – außer der genannten keine weitere Signatur“). Gibt es hinter dem Treffer keine Stelle mehr, entfällt er.
- **Keine Antwort des Laufwerks**: Siehe Nachtrag D7. Die Wartezeit beträgt 10 s, der Wert `c64.drive_status` heißt dann „keine Antwort“.
- **Scrubben ohne gültige Systempartition**: Statt eines Fehlers wird bis X + 144 Blöcke genullt (D6). Voraussetzung bleibt eine gefundene Signatur.
