# Quickstart: CMD-HD-Partitionstabelle

## Voraussetzungen

```bash
cd <Projektordner>
source .venv/bin/activate
```

## Automatische Prüfung

```bash
QT_QPA_PLATFORM=offscreen pytest -q tests/test_partition_table.py tests/test_dhd_analysis.py tests/test_main_window.py
```

## Testfälle

1. CMD-HD-Konfiguration mit gültigem `$E6-$E7`-Offset erstellen.
2. Einzelnen Tabellen-Sektor mit acht Einträgen einlesen.
3. Zwei verkettete Tabellen-Sektoren einlesen und Reihenfolge prüfen.
4. Partition 0 als Systempartition prüfen.
5. PETASCII-Namen und Rohdaten prüfen.
6. Drei-Byte-Start und zwei-Byte-Größe als MSB-SCSI-Blöcke prüfen.
7. Ungültigen Eintrag verwerfen.
8. Ungültige Verkettung, Schleife und Dateiende testen.
9. Eindeutige und stabile Partition-IDs prüfen.

## Unit-Verifikation

- `$E6-$E7` in CMD-Sektoren in absolute Byteposition umrechnen.
- 256-Byte-Tabellensektor nicht als 512-Byte-SCSI-Block lesen.
- 32-Byte-Einträge nicht in falscher Ausrichtung lesen.
- Start und Größe als separate SCSI-Blockwerte dekodieren.

## Regression

- DHD öffnen/schließen.
- CMD-HD-Signatur und rote Markierung.
- Bestehende Datenträgerdarstellung.
- Keine grafischen Partitionselemente dürfen erscheinen.

## Erfolgskriterien

- Alle gültigen Partitionen in Einlesereihenfolge verfügbar.
- Systempartition gekennzeichnet.
- Rohdaten vollständig verfügbar.
- Keine Teilpartitionenliste bei globalem Fehler.
- Einheitengrenzen in Tests abgesichert.
