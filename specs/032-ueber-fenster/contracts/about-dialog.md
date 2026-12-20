# Contract: Menü „Hilfe“ und „Über“-Fenster

## Menüleiste

| Menü | Einträge (in dieser Reihenfolge) | Tastenkürzel |
|---|---|---|
| Datei | Öffnen, Schließen, —, Beenden (unverändert) | keine |
| Hilfe | Über CMD PartitionScout, Über Qt | keine |

- `MainWindow.about_action`: Text „Über CMD PartitionScout“, Menü-Rolle `AboutRole`, öffnet `AboutDialog` modal.
- `MainWindow.about_qt_action`: Text „Über Qt“, Menü-Rolle `AboutQtRole`, ruft `QMessageBox.aboutQt(self, "Über Qt")`.

## AboutDialog

- Fenstertitel: „Über CMD PartitionScout“; modal; schließt mit „Schließen“, Escape und Schließen-Symbol.
- `tabs`: `QTabWidget` mit genau zwei Reitern „Über“ (Index 0, beim Öffnen aktiv) und „Lizenzen“.

### Reiter „Über“

| Inhalt | Text |
|---|---|
| Name | „CMD PartitionScout“ (hervorgehoben) |
| Version | „Version <Version>“ oder „Version unbekannt“ |
| Beschreibung | „Zeigt, was in Abbildern einer CMD HD (DHD-Dateien) steckt: Konfigurationsblock, Partitionstabelle und Partitionen.“ |
| Copyright | „Copyright (c) 2026 ZAK256“ |
| Lizenz | „Veröffentlicht unter der MIT-Lizenz. Lizenzen der mitgelieferten Software: Reiter „Lizenzen“.“ |
| Technische Angaben | Python, Qt, PySide6, Betriebssystem, je Zeile „Bezeichnung: Wert“ |
| Schaltfläche | „Kopieren“: legt `copy_text()` in die Zwischenablage |

### Reiter „Lizenzen“

- Oben `license_list` (`QListWidget`) mit einem Eintrag je `LicenseNotice`, Anzeige „Name Version“; beim Öffnen ist Zeile 0 gewählt.
- Darunter Lizenzbezeichnung und Bezugsquelle als anklickbarer Link, darunter `license_text` (`QPlainTextEdit`, nur lesen) mit dem vollständigen Text des gewählten Eintrags.
- Wechsel der Auswahl ersetzt Bezeichnung, Link und Text.

## Unverändert

- Projektdatei, Sperre, Auswahl in Tabelle und Grafik, Reiter des Hauptfensters und Analyse-Log bleiben beim Öffnen und Schließen beider Fenster gleich (FR-007).
- Kein Log-Eintrag, kein Glossarbegriff (FR-008).
