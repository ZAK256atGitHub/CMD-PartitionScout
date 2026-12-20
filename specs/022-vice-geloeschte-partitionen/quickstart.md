# Quickstart: Gelöschte Partitionen prüfen

## A. Tests ohne VICE (jeder Rechner, CI)

```text
.venv/bin/python -m pytest
```

Erwartet:

- `tests/test_real_images.py` läuft jetzt auch für `geloescht` und besteht (SC-004). Die allgemeinen Prüfungen gelten wie bisher: Partitionen wie `$=P`, Log ohne Fehler, Hinweise wie erwartet.
- Die neuen Prüfungen für Szenarien mit `deleted` bestehen (FR-011, FR-012, SC-005):
  - Reste haben Typ `00` und ihren alten Namen.
  - Die belegten Partitionen liegen lückenlos und ohne Überlappung.
  - Die Zahl der leeren Einträge im Log passt.
  - Mindestens ein Rest hat einen Start in einer belegten Partition.
- Die Hilfstests in `tests/test_vice_testdata_units.py` zum Schrittformat bestehen (FR-003).
- `pytest -rs` zeigt keine zusätzlichen Skips.

## B. Szenariodatei prüfen, ohne VICE

Fehlerhafte Kopie anlegen, z. B. mit zweimal `delete 2`:

```text
python -m tools.vice_testdata build kaputt
```

Erwartet: Meldung mit Datei, Schritt und Grund, Exit-Code 2, kein VICE gestartet. Die Kopie danach wieder löschen.

## C. Szenario `geloescht` erzeugen (US1, SC-001)

Voraussetzungen wie in `specs/021-vice-testdaten-generator/quickstart.md` B. VICE im Hintergrund starten, mit ungepuffertem Log:

```text
python3 -u -m tools.vice_testdata build geloescht
```

Erwartet:

- Eine Zeile je Schritt (zehn Schritte), danach `OK geloescht: …` in höchstens 2 min.
- Unter `test_data/real/` liegen neu `geloescht.dhd.xz` und `geloescht.expected.json`, im Manifest steht `geloescht`.
- `geloescht.expected.json` enthält in `c64.partitions` 0, 1 `ERSTE`, 2 `NEU2`, 4 `VIERTE`, 6 `NEU6` und in `scenario_values.deleted` 3 `DRITTE` und 5 `LETZTE`.

Ein zweiter Aufruf meldet `UNVERÄNDERT geloescht` (SC-003, FR-010).

## D. Bisherige Szenarien und Gesamtlaufzeit (FR-013, SC-002, SC-003)

```text
time python3 -u -m tools.vice_testdata build --all
git status test_data/real/
```

Erwartet:

- `UNVERÄNDERT` für `leer`, `alle_typen`, `volle_tabelle`, `hinter_dateiende` und (nach C) für `geloescht`.
- `git status` zeigt keine Änderungen.
- Gesamtdauer höchstens 12 min.

## E. Fehlerfall beim Löschen (US3, Szenario 1)

Fehler künstlich erzwingen, z. B. vorübergehend in einer Kopie des Szenarios den erwarteten Namen im Code verfälschen oder `DELETE_TIMEOUT` sehr klein setzen. Erwartet:

- `FEHLER` mit Diagnoseordner, darin `fehler.txt` mit Bildschirmtext und `fehler.png`.
- Die Dateien des Szenarios unter `test_data/real/` sind unverändert.
