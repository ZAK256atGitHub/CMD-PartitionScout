# Research: Laufwerk entfernen im Testdaten-Generator (Spec 027)

Vorversuch am 16.12.2026 mit VICE 3.9.0.0, Boot-ROM 2.80, HD-DOS 1.92 und „add drive“ v2.00 von der HD-System-Disk. Wegwerfskripte im Scratchpad: Sie nutzen `ViceSession`, `click_config_mode` und `evaluate` aus dem Werkzeug. Ausgangslage war eine Kopie des ungescrubbten Rohsatzes `luns_grenze` aus dem Arbeitsordner des Generators: DHD 4 MiB, X = 384, Laufwerke `0 0`, `1 0`, `0 1`, Partitionen `GRENZE`, `D81`, `ZWEITE`, `D41`.

## R1 Ablauf von „add drive“ beim Entfernen (Listing)

- **Quelle**: BASIC-Listing von „add drive“ v2.00 (`c1541 -read "add drive"`, `petcat -2`), Zeilen 1160–1230, 1430–2150 und 3620–3870.
- **Bildschirmfolge**: Hinweis zum Konfigurationsmodus („PRESS RETURN TO CONTINUE...“) → RETURN → „ADD OR REMOVE DRIVE (A/R)?“ → `R` + RETURN → „READING HARDWARE BLOCK“ → Warnung („WARNING: REMOVING A DRIVE … ANY PARTITIONS CURRENTLY EXISTING ON THE REMOVED DRIVE AND ANY FOLLOWING ADD-ON DRIVES WILL NO LONGER BE VALID …“) mit `INPUT` „CONTINUE (Y/N)?“ → `Y` + RETURN → Tabelle „CURRENTLY RECOGNIZED SCSI DRIVES“ mit Cursor-Markierung und dem Text „USE THE CURSOR KEYS TO SELECT DRIVE / TO REMOVE - PRESS RETURN TO CONTINUE“.
- **Auswahl**: Der Cursor steht anfangs auf Platz 1, dem Systemlaufwerk. Mit CRSR runter/hoch geht er einen Platz weiter, mit rechts/links 14 Plätze, aber nur auf belegte Plätze. RETURN wählt aus. Platz 1 (ID 0/LUN 0) lehnt das Programm ab: „SORRY... THE SYSTEM DRIVE CANNOT BE REMOVED.“, danach endet es.
- **Rückfrage**: „REMOVE DEV. *d* LUN. *l*“ und „ARE YOU SURE (Y/N)?“ per `GET`, also eine Taste ohne RETURN. Jede andere Taste als `Y` beendet das Programm ohne Änderung.
- **Änderung der Tabelle** (Zeilen 1940–2090): Das Programm schiebt die ID/LUN-Bytes ab dem gewählten Platz um einen Platz nach vorn, bis zur Endmarke einschließlich. Die Startblöcke der folgenden Plätze sinken um die Größe des entfernten Laufwerks (Start des nächsten Platzes minus eigener Start). Auf den Platz hinter der neuen Endmarke kommt wieder Startblock `$FFFFFF`. Danach schreibt es den „hardware block“ (Sektor 5 relativ zum System, 256 Byte bei `X·512 + $500`) zurück. Die Bytes `$5E0–$5FF` (Kennung, Tabellenzeiger, Signatur) gehen dabei unverändert zurück.
- **Partitionstabelle**: Das Programm liest und schreibt sie nicht. Die Warnung sagt das ausdrücklich.
- **Ende**: Die Tabelle wird neu gezeichnet, danach kommen „DRIVE HAS BEEN REMOVED.“ und `READY.`.

## R2 Vorversuch in VICE: mittleres Laufwerk entfernen

- **Ablauf**: Konfigurationsmodus per Menüklick, `LOAD"ADD DRIVE",9`, `RUN`, RETURN, `R` + RETURN, `Y` + RETURN, einmal CRSR runter (`$11`), RETURN, `Y`. Alle Bildschirme kamen wie im Listing, ohne Hänger. Ein Durchgang dauert etwa so lange wie das Eintragen (ca. 8–10 s).
- **Bildschirm am Ende**: Die Tabelle zeigt `0 0`, `0 1`. Hinter dem Platz, auf dem der Cursor zuletzt stand, steht noch die Markierung `_`, die der Bildschirm-Dekoder als `<` liefert, z. B. `  0   1 <`. `parse_drive_table` (Spec 024) lehnt diese Zelle heute ab („Platz 1 der Laufwerkstabelle nicht lesbar: ['0', '1', '<']“). Auch der Auswahlbildschirm und die Rückfrage enthalten die Markierung.
- **Bytes**: Insgesamt haben sich in der DHD-Datei genau 6 Bytes geändert, alle in der Laufwerkstabelle (`$30501–$305AB` bei X = 384):

  | Platz | vorher ID/LUN, Start | nachher ID/LUN, Start |
  |---|---|---|
  | 0 | `00`, 0 | `00`, 0 |
  | 1 | `10`, 8192 | `01`, 8192 |
  | 2 | `01`, 14336 | `FF` (Endmarke), 12288 |
  | 3 | `FF` (Endmarke), 18432 | `FF`, `$FFFFFF` |

  Die Partitionstabelle ist byte-gleich. Die Partitionsstarts (fortlaufende Blocknummern über alle Laufwerke) zeigen danach auf andere Daten: Was vorher auf `.s10` lag (Blöcke 8192–14335), liegt jetzt auf `.s01` (ab 8192), und alles, was vorher auf `.s01` lag, liegt hinter dem Ende der Platte.
- **HD-DOS danach**: Nach dem Neustart meldet Gerät 8 `73, CMD HD DOS V1.92, 00, 00`. `$=P` listet unverändert `0 SYSTEM SYS`, `1 GRENZE NAT`, `2 D81 81`, `3 ZWEITE NAT`, `4 D41 41`. Das gilt mit `.s10` neben der DHD-Datei genauso wie ohne. HD-DOS prüft beim Auflisten also keine Lage gegen die Laufwerke.

## R3 Auswertung der Anwendung nach dem Entfernen

Mit `.s10` neben der DHD-Datei (VICE meldet das Laufwerk weiter am SCSI-Bus):

- Datenträger: `luns_grenze.dhd` (0/0, Start 0, 8192 Blöcke), `luns_grenze.s01` (0/1, Start 8192, 4096 Blöcke), `luns_grenze.s10` (1/0, hinten angeordnet ab 12288, 6144 Blöcke, Hinweis „nicht in Laufwerkstabelle“).
- Partitionen: alle fünf wie `$=P`, keine reicht über das Ende.
- Hinweise im Analyse-Log: nur „Datenträger 2: ID 1 / LUN 0 steht nicht in der Laufwerkstabelle der DHD-Datei; der Datenträger wurde lückenlos hinter den übrigen angeordnet.“ Keine Fehler.
- **Befund für B2**: `ZWEITE` (10320–14416) liegt zum Teil und `D41` (14416–14758) ganz auf dem Bereich, den die Anwendung der ausgetragenen Datei `.s10` zuordnet. `D81` liegt jetzt auf `.s01` statt auf `.s10`. Keine dieser Partitionen bekommt einen Hinweis. HD-DOS würde `D41` hinter dem Ende der Platte suchen. Ein Hinweis „liegt auf einem Datenträger, der nicht in der Laufwerkstabelle steht“ (bzw. „liegt hinter dem Ende der eingetragenen Laufwerke“) wäre aus den Tabellen allein ableitbar. Das gehört zum offenen Punkt B2, nicht zu diesem Feature.

Ohne `.s10`:

- Datenträger: DHD-Datei und `.s01`. Die Grafik zeigt `.s01` bis zum Ende von `D41` (8192 + 6566 Blöcke), den Rest als „nicht gespeichert“.
- Hinweise: `ZWEITE` und `D41` „reicht über das Ende der vorhandenen Dateien hinaus“. Keine Fehler. Das entspricht dem Verhalten bei der Mutation `s01-fehlt` (Spec 025).

## D1 Szenario `luns_entfernt` (Klärung am 16.12.2026)

- **Decision**: ein neues Szenario `luns_entfernt`. Es hat dieselben Laufwerke und Partitionen wie `luns_grenze`, danach wird ID 1/LUN 0 entfernt. Die Datei `.s10` bleibt im eingecheckten Satz. Den Fall ohne `.s10` prüfen die Tests mit einer Kopie des Satzes ohne diese Datei (Fixture `real_set_copy`, wie Spec 025).
- **Rationale**: Ein Bau deckt beide Fälle ab. Der Fall „mit Datei“ entspricht dem Satz, den VICE nach dem Entfernen tatsächlich benutzt, und zeigt den Befund aus R3.
- **Alternatives considered**: ein zweites Szenario, das das letzte Laufwerk entfernt (laut Listing wandert dabei nur die Endmarke nach vorn; geringer Mehrwert); Einchecken ohne `.s10` (dann deckt kein echtes Abbild den Fall mit Datei ab).

## D2 Szenarioformat

- **Decision**: neue Tabellenliste `[[remove_drive]]` mit `id` und `lun`. Die Einträge laufen nach allen Partitionsschritten und nach dem Eintragen aller Laufwerke, in Dateireihenfolge, je ein Durchgang mit frischem VICE im Konfigurationsmodus. Die Datei des entfernten Laufwerks bleibt neben der DHD-Datei. Einen Schlüssel zum Weglassen gibt es nicht (YAGNI, D1).
- **Prüfung beim Laden**: nur mit `[[drive]]`; das Laufwerk steht im Szenario mit `in_table = true`; nicht ID 0/LUN 0; nicht doppelt; unbekannte Schlüssel melden. Fehler mit Datei, Feld und Grund, bevor VICE startet.
- **Rationale**: Das Entfernen ist ein Schritt am Laufwerksbestand, nicht an der Partitionstabelle. Deshalb ist es kein `action` in `[[step]]` (das bliebe HD-Tools vorbehalten), und es braucht keine eigene Reihenfolge gegenüber Partitionsschritten, weil Partitionen auf dem entfernten Laufwerk vorher angelegt sein müssen.
- **Alternatives considered**: `action = "remove_drive"` in `[[step]]` (mischt HD-Tools und „add drive“ und gilt nicht für Szenarien mit `[[partition]]`); `in_table = "removed"` an `[[drive]]` (verbirgt die Reihenfolge mehrerer Entfernungen).

## D3 Bedienung und Erfolgskontrolle

- **Decision**: Neue Funktion `remove_drive` in `hdtools.py`. Das Werkzeug berechnet den Platz des Laufwerks aus der aktuellen Tabelle (Erwartung) und drückt CRSR runter entsprechend oft. Bei der Rückfrage prüft es „REMOVE DEV. *d* LUN. *l*“ und antwortet bei einer Abweichung mit `N` (Bau scheitert, nichts abgelegt), sonst mit `Y`. Danach wartet es auf „DRIVE HAS BEEN REMOVED.“ und `READY.` und liest die Tabelle.
- `parse_drive_table` ignoriert künftig die Cursor-Markierung `<` am Ende einer Zelle. Der Auswahlbildschirm der Entfernung enthält sie; beim Eintragen kommt sie nicht vor, die bisherigen Sollwerte bleiben also gleich.
- Hänger und nicht gesetzter Konfigurationsmodus werden wie beim Eintragen behandelt: Neustart, höchstens `MAX_HANG_RESTARTS`. Fehlt das Laufwerk danach schon in der Tabelle der Datei, gilt der Durchgang als erledigt.
- Die Tabelle nach dem letzten Durchgang muss der Erwartung entsprechen (Szenarioreihenfolge ohne entfernte Laufwerke), sonst wird nichts abgelegt (FR-005).

## D4 Sollwerte und Ablage

- **Decision**: `c64.drives` ist die Tabelle, die „add drive“ nach dem letzten Entfernen zeigt (für `luns_entfernt`: `[0,0]`, `[0,1]`). Neu ist `scenario_values.removed_drives` (Liste von `{"id", "lun"}`), nur bei Szenarien mit `[[remove_drive]]`, damit die bisherigen `expected.json` byte-gleich bleiben. `scenario_values.drives` bleibt unverändert (alle Dateien, `in_table` wie eingetragen).
- Manifest, Scrubben und Entpacken bleiben wie in Spec 024: Alle LUN-Dateien einschließlich `.s10` werden vollständig genullt und eingecheckt.
- `expected_hints` für `luns_entfernt`: der Hinweis „ID 1 / LUN 0 steht nicht in der Laufwerkstabelle“ (R3).

## D5 Analyse-Log und Anwendung

- **Decision**: keine Änderung an `src/`, `evaluate.py` oder `analyse()` in `tests/test_analysis_log.py`. Neue Tests mit dem echten Abbild: Laufwerke und Startblöcke wie `c64.drives` plus `.s10` hinten, Partitionen wie `$=P`, der erwartete Hinweis, keine Fehler, Abdeckungstest (`tests/log_coverage.py`) mit und ohne `.s10`. Ohne `.s10` gibt es die Hinweise „reicht über das Ende“ für Partition 3 und 4.
- Der Befund aus R3 (Partitionen auf einem ausgetragenen Laufwerk ohne Hinweis) wird in `docs/OFFENE_PUNKTE.md` beim Punkt B2 („Partitionen auf fehlenden Datenträgern“) mit `luns_entfernt` als Testgrundlage ergänzt. Für B1b (Datei in der Mitte gekürzt) taugt das Abbild nicht direkt, weil keine Datei gekürzt ist; das wird dort vermerkt.

## R4 Laufzeit und Größe

- Bau von `luns_entfernt`: wie `luns_grenze` (ca. 50 s) plus ein Durchgang „add drive“ (ca. 10 s), also ungefähr 1 min.
- Eingecheckte Dateien: wie `luns_grenze` (DHD-Datei mit xz wenige KB, zwei LUN-Dateien aus Nullen je wenige KB), deutlich unter 1 MiB (SC-005).
- Testsuite: ein weiterer kleiner Satz, geschätzt unter 1 s mehr (SC-006, Grenze 5 s).
- **Nachtrag Ausgangslage (T003, 16.12.2026)**: Vor dem Feature ergab `.venv/bin/python -m pytest -q --durations=10` 802 Tests in 30,5 s.
- **Nachtrag Bau (T016, 16.12.2026)**: Erster Lauf von `build luns_entfernt` 7 min 32 s, Ergebnis `NEU`. Einzelne Schritte dauerten wegen der bekannten Aussetzer der VM lange: Installation 1 min 57 s, ein Laufwerk 96 s, das Lesen der Tabelle in HD-Tools 38 s bzw. 53 s, das Entfernen 73 s. Der zweite Lauf dauerte 109 s, davon 15 s für das Entfernen, Ergebnis `UNVERÄNDERT`. `build luns_grenze` dauerte 60 s, Ergebnis `UNVERÄNDERT` (SC-003). Sollwerte: `c64.drives` = `[[0,0],[0,1]]`, Status `73, CMD HD DOS V1.92, 00, 00`, `$=P` mit SYSTEM, GRENZE, D81, ZWEITE, D41, keine Abweichungen. Manifest mit `lun_files` für `.s01` und `.s10`, beide vollständig genullt; „gescrubbt und Auswertung verglichen“ ohne Abweichung (FR-010). Eingecheckt sind zusammen 3,7 KB (DHD 1 KB, `.s01` 0,4 KB, `.s10` 0,6 KB, Sollwerte 1,6 KB; SC-005).
- **Nachtrag Tests (T017/T018/T022, 16.12.2026)**: Der parametrisierte Test `test_drives_lie_in_table_order` zählte bisher nur Laufwerke mit `in_table = false` als „außerhalb der Tabelle“; er leitet sie jetzt aus `c64.drives` ab, damit auch entfernte Laufwerke passen. Die Auswertung der Anwendung entspricht R3; kein Absturz, kein falscher Wert (T019 entfällt). Ganze Suite danach: 844 Tests in 26,9 s (vorher 30,5 s; die Abweichung liegt in der Messschwankung, SC-006 ist erfüllt).
