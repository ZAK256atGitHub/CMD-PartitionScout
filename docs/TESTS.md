# Tests und Testabbilder

Diese Datei beschreibt, wie CMD PartitionScout getestet wird und welche Testabbilder dafür im Repo liegen: was jedes Abbild enthält, was damit geprüft wird, wie es entstanden ist und wie es neu erzeugt wird.

## Tests ausführen

```bash
python -m tools.check              # ruff, mypy und pytest, immer alle drei
pytest                             # nur die Tests
pytest tests/test_real_images.py   # nur eine Datei
```

Die Testsuite hat rund 1250 Tests und läuft in gut einer Minute. Sie braucht weder VICE noch ROMs: Sie nutzt nur die eingecheckten Abbilder unter `test_data/real/`. Die Oberflächentests laufen ohne sichtbares Fenster.

## Arten von Tests

| Art | Dateien | Was geprüft wird |
|---|---|---|
| Auswertung | `test_dhd_analysis.py`, `test_dev_block.py`, `test_partition_table.py`, `test_disk_set.py`, `test_disk_set_analysis.py`, `test_partition_layout.py`, `test_project_file.py`, `test_file_lock.py`, `test_file_lock_linux.py`, `test_file_lock_windows.py` | Signatursuche, Konfigurationsblock, Partitionstabelle, Verteilung auf die Laufwerke, Öffnen und Sperren, meist mit kleinen, im Test gebauten Daten |
| Echte Abbilder | `test_real_images.py` | Die Auswertung jedes Testabbilds stimmt mit den Sollwerten überein, die HD-DOS selbst geliefert hat (siehe unten) |
| Mehrere Laufwerke | `lun_fixtures.py` | Im Test gebaute Sätze aus DHD- und LUN-Dateien, z. B. für fehlende oder gekürzte Dateien. Sie sind gegen das VICE-Abbild `luns_grenze` geprüft |
| Analyse-Log | `test_analysis_log.py`, `test_analysis_log_view.py`, `log_coverage.py` | Jeder Schritt, jede Entscheidung und jeder Hinweis der Ansichten steht auch im Log |
| Oberfläche | `test_main_window.py`, `test_partition_table_view.py`, `test_disk_view.py`, `test_dev_block_view.py`, `test_partition_bar.py`, `test_area_split.py` | Menüs, Reiter, gemeinsame Auswahl von Tabelle und Grafik, Legende, Größe der Bereiche |
| Beschädigte Abbilder | `mutations.py`, `test_mutations.py`, `test_mutations_gui.py` | 55 benannte Beschädigungen echter Abbilder (abgeschnitten, Bytes gekippt, Tabellenende fehlt) und ein Durchlauf über jedes Byte von Konfigurationsblock und Partitionstabelle: keine Abstürze, keine Hänger, sinnvolle Hinweise (Spec 025) |
| Vergleichsdateien | `snapshots.py`, `test_*_snapshots.py`, `tests/snapshots/` | Das ganze Analyse-Log (90 Fälle), der Konfigurationsblock und jeder Lauf des Testdaten-Generators ohne VICE sind als JSON festgehalten. Ändert sich etwas gewollt, werden die Dateien mit `CMD_PS_UPDATE_SNAPSHOTS=1` neu geschrieben und im Diff geprüft |
| Testdaten-Generator | `test_vice_testdata_*.py`, `test_scrub.py` | Szenario-Dateien, Kommandozeile, Ablauf von `build` mit Ersatzobjekten statt VICE, Scrubben |
| Werkzeuge | `test_check.py`, `test_mutation_tool.py`, `test_mutmut_isolation.py`, `test_requirements_lock.py` | `tools/check.py`, `tools/mutation.py`, feste Paketversionen |

Dazu kommen Mutationstests mit mutmut (`python -m tools.mutation`, rund 10 Minuten, nicht Teil von `tools.check`). Sie bauen kleine Fehler in die Auswertung ein und prüfen, ob die Tests jeden davon bemerken. Einzelheiten: [MUTATIONSTESTS.md](MUTATIONSTESTS.md). Welche Anforderung der Specs durch welchen Test abgedeckt ist, steht in [SPEC_ABDECKUNG.md](SPEC_ABDECKUNG.md).

## Testabbilder

### Wie sie entstehen

Die Abbilder unter `test_data/real/` sind echte CMD-HD-Abbilder. Die Strukturen darin hat nicht unser Code geschrieben, sondern echtes HD-DOS 1.92 mit HD-Tools 1.12 im Emulator VICE 3.9. Der Testdaten-Generator (`tools/vice_testdata/`, Spec 021) steuert dazu VICE ohne sichtbares Fenster:

1. Leere Datei anlegen und HD-DOS mit `create sys` von der HD-System-Disk installieren.
2. Mit HD-Tools die Schritte des Szenarios ausführen: Partitionen anlegen und löschen, mit „add drive“ weitere Laufwerke eintragen oder entfernen.
3. Vom emulierten C64 die Sollwerte holen: die Partitionsliste `LOAD"$=P",8` und den Laufwerksstatus.
4. Scrubben: Vom Dateianfang bis zum Ende der Systempartition wird alles genullt, also HD-DOS, GEOS-Treiber und Boot-Bereich. Ausgenommen sind nur Konfigurationsblock und Partitionstabelle. Die von HD-Tools angelegten Partitionen bleiben stehen; sie enthalten nur leere, frisch formatierte Dateisysteme. LUN-Dateien werden ganz genullt. Vorher und nachher muss die Anwendung dasselbe auswerten.
5. Mit xz packen und ablegen.

So prüfen die Tests unseren Parser gegen eine unabhängige Quelle: Was HD-DOS über das Abbild sagt, muss auch die Anwendung herauslesen.

### Dateien

Je Szenario liegen unter `test_data/real/`:

- `<szenario>.dhd.xz`: das gescrubbte Abbild, mit xz gepackt. Entpackt sind die meisten Abbilder 32 MiB groß, gepackt nur wenige KB.
- `<szenario>.s<ID><LUN>.xz`: bei mehreren Laufwerken die Dateien der weiteren SCSI-Laufwerke.
- `<szenario>.expected.json`: die Sollwerte, die der C64 geliefert hat, dazu die Werte aus der Szenario-Datei (z. B. gelöschte Nummern, Startblock).

Gemeinsam für alle gilt `manifest.json`: Entstehungsdatum, VICE-Version, Beschreibung, Größe, SHA-256 von Roh- und gescrubbtem Abbild und die genullten Bereiche. Die Szenarien selbst sind als TOML-Dateien unter `tools/vice_testdata/scenarios/` beschrieben.

Die Tests entpacken die Abbilder über das Fixture `real_image` in einen temporären Ordner. Große Sätze (ab 256 MiB oder mit LUN-Dateien) werden nur einmal je Testlauf entpackt. Ein eigener Test hält die eingecheckten Dateien klein: je Szenario höchstens 1 MiB, mit LUN-Dateien höchstens 2 MiB.

### Die Szenarien

Die Plattengröße ist die Größe der DHD-Datei. Partitionen zählen ohne die Systempartition 0.

| Szenario | Platte | Inhalt | Prüft vor allem | Spec |
|---|---|---|---|---|
| `leer` | 32 MiB | Nur HD-DOS installiert, nur die Systempartition | Signatur, Konfigurationsblock, leere Tabelle | 021 |
| `alle_typen` | 32 MiB | Je eine Partition jedes Typs aus HD-Tools (Native, 1541, 1571, 1581, 1581 CP/M, Druckpuffer, Foreign), außerhalb der Nummernfolge angelegt | Typen, Größen, Lage nach Reihenfolge des Anlegens statt nach Nummer | 021 |
| `volle_tabelle` | 32 MiB | Alle Nummern 1–254 belegt, je Native mit 256 Blöcken | Volle Partitionstabelle über alle Sektoren | 021 |
| `hinter_dateiende` | 1 MiB | Datei von 1 MiB an einer Platte von 8 MiB; die letzte 1581-Partition reicht über das Dateiende | Hinweis „reicht über das Ende der Datei“ | 021 |
| `geloescht` | 32 MiB | Partitionen in der Mitte und am Ende gelöscht, eine Nummer wiederverwendet, eine neue angehängt | Reste gelöschter Partitionen (Typ `00`), Nachrücken ohne Lücke | 022, 029 |
| `folgesektoren` | 32 MiB | Reste in weiteren Sektoren der Partitionstabelle: Sektor 1 gemischt, Sektor 2 nur Reste | Zählung und Anzeige der Reste über Sektorgrenzen | 023 |
| `klein` | 2 MiB | Sehr kleine Platte, nach dem System bleibt Platz für wenige Partitionen | Kleine Plattengröße | 023 |
| `gross` | 256 MiB | Vier Native-Partitionen zu 8 MiB, danach Partitionen hinter 32 MiB | Große Platte, große Startblöcke | 023 |
| `start_null` | 32 MiB | Startblock 0: das System beginnt am Anfang der Datei | Signatur bei X = 0 | 023 |
| `start_hoch` | 32 MiB | Startblock 4096: darunter liegen 2 MiB Nullen | Signatursuche über 32 leere Stellen | 023 |
| `start_max` | 32 MiB | Startblock 32640, die Obergrenze von `create sys` | Größter Startblock | 026 |
| `altes_system` | 32 MiB | Altes System bei 384 unter einem neuen bei 4096, aus zwei Installationen zusammengesetzt | Hinweis „weitere Signatur“; HD-DOS und Anwendung nehmen die erste ab X = 0 | 026 |
| `neuinstallation_abgebrochen` | 32 MiB | Zweites `create sys` bei 4096 ohne Löschen darunter; HD-DOS schreibt ins alte System, `rewrite dos` bricht mit „WRITE ERROR 4“ ab | Beschädigtes System, verworfene Systempartition | 026 |
| `luns_grenze` | 4 MiB + 2 Laufwerke | Zwei weitere Laufwerke in gemischter Reihenfolge (ID 1/LUN 0 vor ID 0/LUN 1), zwei Partitionen über Laufwerksgrenzen | Laufwerkstabelle, LUN-Dateien, Partitionen über zwei Laufwerke | 024 |
| `luns_loeschen` | 4 MiB + 2 Laufwerke | Löschen vor Partitionen auf einem anderen Laufwerk: Partitionen rücken von `.s10` in die DHD-Datei, danach neue Partition über die Grenze | Nachrücken über Laufwerksgrenzen | 024 |
| `luns_loeschfehler` | 4 MiB + 2 Laufwerke | Kleine erste Partition gelöscht, HD-DOS bricht beim Nachrücken über die Grenzen ab, die Tabelle bleibt unverändert | Bekannter Löschfehler von HD-DOS über mehrere Laufwerke | 024 |
| `viele_luns` | 4 MiB + 55 Laufwerke | 54 weitere Laufwerke in gemischter Reihenfolge (55 in der Laufwerkstabelle, das Maximum) und ID 6/LUN 7 außerhalb der Tabelle | Volle Laufwerkstabelle, Hinweis „steht nicht in der Laufwerkstabelle“ | 024 |
| `luns_entfernt` | 4 MiB + 2 Laufwerke | Wie `luns_grenze`, danach ID 1/LUN 0 mit „add drive“ entfernt; die Datei `.s10` bleibt daneben | Datei außerhalb der Laufwerkstabelle, Partitionen, die HD-DOS nicht erreicht | 027, 028 |

Die genauen Schritte jedes Szenarios stehen in seiner TOML-Datei, die Befunde beim Erzeugen in `research.md` der jeweiligen Spec.

### Neu erzeugen

Zum Erzeugen braucht es Linux mit VICE 3.9, Xvfb, die ROMs des C64 und das Boot-ROM der CMD HD sowie die HD-System-Disk mit HD-DOS 1.92 und HD-Tools 1.12. ROMs und System-Disk sind urheberrechtlich geschützt und gehören nicht zum Projekt. Einrichtung und alle Einzelheiten: [tools/vice_testdata/README.md](../tools/vice_testdata/README.md).

```bash
python -m tools.vice_testdata build --list     # Szenarien auflisten
python -m tools.vice_testdata build leer       # ein Szenario
python -m tools.vice_testdata build --all      # alle, rund 25 Minuten
```

Ergibt ein Neuaufbau byte-gleiche Dateien, meldet das Werkzeug `UNVERÄNDERT` und lässt alles stehen. Sonst zeigt es die abweichenden Byte-Bereiche. Ein neues Szenario ist eine neue TOML-Datei unter `tools/vice_testdata/scenarios/`.

### Abbilder aus der Community

Echte Abbilder von CMD-HD-Besitzern lassen sich mit demselben Werkzeug scrubben, bevor sie eingecheckt werden:

```bash
python -m tools.vice_testdata scrub QUELLE.dhd ZIELORDNER --xz
```

Es nullt alles außer Konfigurationsblock und Partitionstabelle, auch in den LUN-Dateien. Damit bleiben keine Dateien oder Programme der Besitzer im Abbild. Partitionsnamen bleiben erhalten.
