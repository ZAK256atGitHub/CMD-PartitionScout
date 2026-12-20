# Quickstart: Mutationstests prüfen

## Voraussetzungen

- Projektumgebung wie bisher (`.venv` mit pytest und PySide6)
- eingecheckte Abbilder unter `test_data/real/` (keine VICE-Installation nötig)

## Ablauf

1. Nur die Mutationstests:

   ```bash
   python -m pytest -q tests/test_mutations.py tests/test_mutations_gui.py
   ```

   Erwartet: alles grün. Die Test-IDs nennen jede Beschädigung, z. B. `test_mutation[folgesektoren-kette-rueckverweis]`.

2. Einen einzelnen Fall nachvollziehen:

   ```bash
   python -m pytest -q "tests/test_mutations.py::test_mutation[luns_grenze-s01-fehlt]" -vv
   ```

   Bei einem Fehlschlag nennt die Meldung Schritt, gefundene Stufe, Ergebnis und Stichwort (contracts/mutation-catalog.md).

3. Ganze Testsuite mit Zeitmessung:

   ```bash
   python -m pytest -q --durations=10
   ```

   Erwartet: alles grün; Gesamtlaufzeit höchstens ca. 15 s über dem Stand vor dem Feature (ca. 19 s → höchstens ca. 34 s, SC-004). Der Durchlauf `test_byte_sweep_never_fails` sollte unter 5 s liegen.

4. `test_data/` unverändert (SC-006):

   ```bash
   git status --short test_data/
   ```

   Erwartet: keine Ausgabe.

5. Befunde (FR-010, FR-012): In `research.md` stehen die Nachträge zu B1, B2 und weiteren Befunden; jeder `open_item` im Katalog steht in `docs/OFFENE_PUNKTE.md`; der Punkt „Mutationstests auf Basis echter Abbilder“ ist abgehakt.

## Fehlersuche

- Hängt ein Lauf, beendet `faulthandler` den Durchlauf nach 60 s mit Stacktrace (research R2).
- Eine Beschädigung im Scratchpad ansehen: `prepare()` aus `tests/mutations.py` in einen eigenen Ordner aufrufen und die Datei mit der Anwendung öffnen (Reiter „Analyse“).
