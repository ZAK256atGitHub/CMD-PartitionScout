# Quickstart: Ziehbarer Trenner zwischen oberem und unterem Bereich

## Automatische Tests

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/test_area_split.py tests/test_main_window.py tests/test_partition_table_view.py
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest
```

Erwartung: alle Tests grün. Prüfumfang siehe [contracts/area-splitter.md](contracts/area-splitter.md).

## Manuelle Prüfung

1. `.venv/bin/python -m cmd_partitionscout` starten. Der obere Bereich ist wie bisher 320 px hoch.
2. Die Maus auf den Zwischenraum unter der Reiterleiste bewegen: Der Zeiger zeigt „Höhe verschieben“.
3. Eine Projektdatei mit vielen Partitionen öffnen und den Trenner nach unten ziehen, deutlich über die Fenstermitte hinaus: Die Tabelle zeigt mehr Zeilen, die Datenträgeransicht wird kleiner und scrollt bei Bedarf.
4. Den Trenner ganz nach oben und ganz nach unten ziehen: Reiterleiste und eine Laufwerkszeile bleiben immer sichtbar.
5. Zu „DevBlock“ wechseln: Der Trenner bleibt an derselben Stelle.
6. Zu „Analyse“ wechseln: Die Aufteilung ist 3 : 2. Den Trenner verschieben, zurück zu „Partitionen“ (wieder die Position aus Schritt 3) und erneut zu „Analyse“ (wieder die eigene Position).
7. Einen Sprung aus dem Analyse-Log auf eine Partition auslösen: Der Reiter wechselt, die Aufteilung von „Partitionen“ gilt.
8. Die Datei schließen und eine andere öffnen: Die Aufteilungen bleiben.
9. Die Anwendung beenden und neu starten: Es gilt wieder die Standardaufteilung.
