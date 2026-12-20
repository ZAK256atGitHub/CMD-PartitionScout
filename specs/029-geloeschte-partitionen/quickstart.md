# Quickstart: Reste gelöschter Partitionen prüfen (Spec 029)

## Voraussetzungen

- Projektumgebung wie bisher (`.venv`).
- Echte Abbilder unter `test_data/real/`. Die Fixtures entpacken sie selbst nach `tmp_path`.

## Automatische Prüfung

```bash
.venv/bin/python -m pytest -q
```

Erwartet: alle Tests grün, Laufzeit höchstens 5 s länger als vor Spec 029 (SC-005). Gezielt:

```bash
.venv/bin/python -m pytest -q tests/test_partition_table.py tests/test_real_images.py \
    tests/test_analysis_log.py tests/test_partition_table_view.py tests/test_partition_bar.py \
    tests/test_disk_set.py tests/test_main_window.py tests/test_mutations.py
```

## Szenarien von Hand

Zum Öffnen erst entpacken, z. B. `xz -dk test_data/real/geloescht.dhd.xz -c > /tmp/geloescht.dhd`. Danach die Anwendung starten (`.venv/bin/python -m cmd_partitionscout`) und die Datei öffnen.

| # | Abbild | Erwartung |
|---|---|---|
| 1 | `geloescht` | Partitionstabelle: 5 Partitionen, darunter kursiv und gedämpft 3 DRITTE (870, 1600) und 5 LETZTE (3153, 342), Typ „gelöscht“. Kein Überlappungshinweis. |
| 2 | `geloescht`, Zeile 3 auswählen | Grafik: blaue gestrichelte Umrandung über Block 870–2469, keine Auswahlmarkierung. Ein Klick auf eine Partition in der Grafik entfernt die Umrandung und wählt die Partition aus. |
| 3 | `geloescht`, Reiter „Analyse“ | Schritt „Partitionstabelle lesen“: zwei Einträge „Rest einer gelöschten Partition“ mit Sprungziel. Ein Klick wählt die Zeile in der Tabelle aus. Ergebnis „5 Partitionen gefunden, dazu 2 Reste gelöschter Partitionen.“ Im Glossar steht „gelöschte Partition“. |
| 4 | `folgesektoren` | Reste 10, 17, 18, 20 (alle Start 1212). Die Zählung der leeren Einträge je Sektor ist um die Reste kleiner. |
| 5 | `luns_loeschen`, Rest 1 GRENZE auswählen | Umrandung auf zwei Datenträgern (der Rest reicht über die Grenze, Start 528, 8192 Blöcke). |
| 6 | `leer`, `alle_typen`, `volle_tabelle` | Keine Rest-Zeilen, keine Umrandung, Log unverändert. |
| 7 | Mutation `alle_typen-groesse-null` (über `tests/mutations.py`) | 8 Partitionen. Log: Hinweis „Sie ist laut Partitionstabelle 0 Blöcke groß.“ an Partition 4. |

## Sollwerte des Generators

Ein Neubau ist nicht nötig, weil keine erwarteten Hinweise neu dazukommen (FR-012). Zur Gegenprobe kann man optional `python -m tools.vice_testdata build geloescht` laufen lassen. Erwartet wird `UNVERÄNDERT`.
