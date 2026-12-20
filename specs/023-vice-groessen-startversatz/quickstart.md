# Quickstart: Plattengrößen, Startversatz und Reste in Folgesektoren prüfen

## A. Tests ohne VICE (jeder Rechner, CI)

Vorher einmal die Laufzeit der Testsuite messen (R7):

```text
.venv/bin/python -m pytest -q --durations=10
```

Nach dem Feature dasselbe noch einmal. Erwartet:

- `tests/test_real_images.py` läuft für die fünf neuen Szenarien `klein`, `gross`, `start_null`, `start_hoch` und `folgesektoren` und besteht: Partitionen wie `$=P`, Log ohne Fehler, Hinweise wie erwartet, kein HD-DOS im Abbild.
- Die neuen Prüfungen bestehen:
  - Plattengröße: Laufwerkstabelle und Ende des verfügbaren Bereichs passen zur Größe, Partitionen ohne Überlappung (FR-004). Bei `gross` beginnt eine Partition hinter 32 MiB (FR-003).
  - Startversatz: Die Signatur liegt bei `scenario_values.start_block`, und das Analyse-Log nennt dieses X (FR-010).
  - Folgesektoren: Reste in mindestens zwei Folgesektoren, einer davon ohne belegte Einträge, Zählung im Log stimmt (FR-011, FR-012).
- Die Hilfstests in `tests/test_vice_testdata_units.py` zu `start_block` bestehen (FR-006).
- Die Laufzeit wächst um höchstens 30 s (SC-004), `pytest -rs` zeigt keine zusätzlichen Skips.

## B. Szenariodatei prüfen, ohne VICE

Kopie eines Szenarios mit `start_block = 4100` oder einem zu großen Startblock anlegen:

```text
python -m tools.vice_testdata build kaputt
```

Erwartet: Meldung mit Datei, Feld `start_block` und Grund, Exit-Code 2, kein VICE gestartet. Die Kopie danach wieder löschen.

## C. Neue Szenarien erzeugen (US1–US3)

Voraussetzungen wie in `specs/021-vice-testdaten-generator/quickstart.md` B. Im Hintergrund starten, mit ungepuffertem Log:

```text
python3 -u -m tools.vice_testdata build start_null
python3 -u -m tools.vice_testdata build start_hoch
python3 -u -m tools.vice_testdata build klein
python3 -u -m tools.vice_testdata build gross
python3 -u -m tools.vice_testdata build folgesektoren
```

Erwartet:

- Je Szenario `OK <name>: …`. Bei `start_null` und `start_hoch` nennt die Installationszeile den Startblock.
- Unter `test_data/real/` liegen `<name>.dhd.xz` (höchstens 1 MiB, SC-005), `<name>.expected.json` und ein Manifesteintrag.
- Ein zweiter Lauf je Szenario meldet `UNVERÄNDERT` (FR-014, SC-002).

Beim ersten Lauf festhalten (research R3, R7, R9): Dauer je Szenario, Dauer des Größenfelds bei `gross`, Größe von `gross.dhd.xz`.

## D. Bisherige Szenarien unverändert (FR-015)

```text
python3 -u -m tools.vice_testdata build leer
python3 -u -m tools.vice_testdata build alle_typen
```

Erwartet: beide `UNVERÄNDERT`, also auch die Installation mit Vorgabe 384 byte-gleich. `build --all` ist nicht nötig, weil sich das Anlegen und Löschen nicht ändert. Wer es trotzdem laufen lässt: alle zehn Szenarien `UNVERÄNDERT` im zweiten Lauf.
