# Quickstart: Analyse-Log prüfen

## Voraussetzungen

- `.venv` mit PySide6 und pytest (wie bisher)
- `test_data/drive56.dhd`, optional `test_data/empty_x64sc_.dhd` und `test_data/drive56/` (fehlen sie, werden die Tests übersprungen)

## Automatische Tests

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/test_analysis_log.py tests/test_analysis_log_view.py tests/test_main_window.py -q
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q        # Gesamtsuite, keine Regression
```

Erwartet: alles grün. Insbesondere werden geprüft:

- SC-001: `drive56.dhd` → Schritte 1–10, Schritt 6 mit 56 Einträgen, Slot 55 „Endmarke“ mit 3160064.
- SC-002: `empty_x64sc_.dhd` → Slot 1 Endmarke 8388607, Slots 2–55 „hinter Endmarke – ignoriert“.
- SC-003: Jede `DiskNote`, jeder rote Slot und jede Partitionswarnung findet sich im Log (synthetische Images aus `tests/lun_fixtures.py`).
- SC-005: Ein gesperrtes LUN-File (Fake-Lock-Backend) ergibt ein Log, das mit „Öffnen abgebrochen“ und dem Namen dieser Datei endet.
- SC-007: Die Zeilenanzahl von `log_to_text` entspricht `entry_count`.
- Bestehende Tests für `read_partition_table`, `find_cmd_hd_signature` und `ProjectFileManager` bleiben unverändert grün.

## Manuelle Prüfung

```bash
.venv/bin/python -m cmd_partitionscout
```

1. Datei → Öffnen → `test_data/drive56.dhd`. Der Reiter bleibt „Partitionen“. Danach „Analyse“ wählen: zehn nummerierte Schritte, Kopfzeile mit Dateiname und Uhrzeit.
2. Schritt 6 aufklappen und „Slot 3“ doppelklicken: Der Reiter DevBlock ist aktiv, Slot 3 ist gewählt, die Bytes sind im Hex-Dump hervorgehoben, und die Grafik markiert Datenträger 3.
3. Zurück zu „Analyse“, Schritt 7 aufklappen und eine Partition doppelklicken: Der Reiter „Partitionen“ ist aktiv, die Partition ist gewählt und in der Grafik markiert.
4. Schritt 8 aufklappen und einen Datenträger doppelklicken: Die Infobox in der Grafik ist markiert, der Reiter bleibt „Analyse“.
5. Über die Maus auf einen Eintrag mit „Slot“ zeigen: Der Tooltip erklärt den Begriff.
6. „Kopieren“ wählen und in einen Editor einfügen: Alle Ebenen erscheinen eingerückt, auch zugeklappte.
7. „Speichern …“ wählen: Der vorgeschlagene Name ist `drive56_analyse.md` im Ordner `test_data`. Nach dem Speichern die Datei in einer Markdown-Vorschau öffnen: Übersichtstabelle mit Links, je Schritt Überschrift und Eintragstabelle, am Ende „Begriffe“. In einen schreibgeschützten Ordner speichern ergibt ein Meldungsfenster.
8. `test_data/drive56/drive56.dhd` öffnen: Schritte mit Hinweisen zeigen orange Stufe und die Anzahl, Schritte mit Fehler sind aufgeklappt.
9. Eine nicht-DHD-Datei mit Endung `.dhd` (z. B. eine umbenannte Textdatei) öffnen: Schritt 4 zeigt die geprüften Stellen und „keine Signatur“ (Fehler), die Schritte 5–7 und 9 sind als übersprungen mit Grund markiert.
10. Datei → Schließen: Das Log zeigt „Noch keine Datei geöffnet“, und die Schaltflächen sind deaktiviert.
