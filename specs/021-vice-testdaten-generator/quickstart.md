# Quickstart: Testdaten-Generator mit VICE prüfen

## A. Tests ohne VICE (jeder Rechner, CI)

```text
.venv/bin/python -m pytest
```

Erwartet:

- `tests/test_real_images.py` läuft für jedes Szenario aus `test_data/real/manifest.json`, also `leer`, `alle_typen`, `volle_tabelle` und `hinter_dateiende`, und besteht (SC-002, SC-003, SC-004).
- `tests/test_scrub.py` besteht (FR-027a, SC-008).
- Für die acht umgestellten Tests zu `empty_x64sc_.dhd` gibt es kein `SKIPPED` mehr. Prüfen mit `pytest -rs`: als übersprungen erscheinen nur die drei Tests zu `test_data/drive56/` (FR-032).
- Zum Gegencheck die lokale Datei `test_data/empty_x64sc_.dhd` umbenennen: Das Ergebnis bleibt gleich.

Die Laufzeit der Testsuite steigt um höchstens 5 s, gemessen mit `pytest --durations=10` (SC-005). Alle Dateien `test_data/real/*.xz` zusammen sind höchstens 1 MB groß, prüfen mit `du -ch test_data/real/*.xz` (SC-005).

## B. Voraussetzungen fürs Erzeugen (nur Entwicklerrechner)

Die Einzelheiten stehen in `tools/vice_testdata/README.md`:

- VICE 3.9 (`x64sc`), `Xvfb`, `libX11`, `libXtst`
- ROMs unter `~/.local/share/vice/{C64,DRIVES}` mit den Standardnamen
- HD-System-Disk und Einstellungsdatei `~/.config/cmd-partitionscout/vice_testdata.toml`

Fehlende Voraussetzung prüfen (US5):

```text
CMDPS_VICE_HD_SYSTEM_SYSTEM_DISK=/gibt/es/nicht.d64 python -m tools.vice_testdata build leer
```

Erwartet: Meldung mit Pfad und Abhilfe, Exit-Code 2, kein VICE-Prozess gestartet.

## C. Ein Szenario erzeugen (US1, US3)

```text
python -m tools.vice_testdata build leer
git status test_data/real/
```

Erwartet:

- Schrittzeilen, dann `OK leer`, und `leer.dhd.xz`, `leer.expected.json` und `manifest.json` sind neu bzw. geändert.
- Danach meldet `pgrep -a x64sc; pgrep -a Xvfb` keine Prozesse des Werkzeugs (SC-006).
- Das Rohabbild liegt unter `~/.local/share/cmd-partitionscout/vice_testdata/raw/leer.dhd`, nicht im Repo (FR-024).

## D. Alle Szenarien und Reproduzierbarkeit (SC-001, SC-010)

```text
time python -m tools.vice_testdata build --all
python -m tools.vice_testdata build --all
git status --short test_data/real/
```

Erwartet:

- Der erste Lauf dauert höchstens 10 min.
- Der zweite Lauf meldet viermal `UNVERÄNDERT`, und `git status` zeigt nach dem zweiten Lauf keine weiteren Änderungen.

## E. Fehlschlag beim Konfigurationsmodus (SC-007)

```text
CMDPS_VICE_CLICK_CONFIG_ITEM="10,10" python -m tools.vice_testdata build alle_typen
```

Erwartet:

- `FEHLER alle_typen: Konfigurationsmodus nicht angenommen …` mit einem Diagnoseordner, der Bildschirmfotos (PNG) enthält, und Exit-Code 1.
- `test_data/real/alle_typen.*` bleibt unverändert, und es laufen keine Prozesse weiter.

## F. Abbruch mit Strg+C (SC-006)

`build volle_tabelle` starten und während des Anlegens Strg+C drücken.

Erwartet: Exit-Code 130, keine VICE- bzw. Xvfb-Prozesse, `test_data/real/` unverändert.

## G. Community-Abbild scrubben (US4)

```text
python -m tools.vice_testdata scrub test_data/drive56.dhd /tmp/scrubbed/
cmp test_data/drive56.dhd /tmp/scrubbed/drive56.dhd   # unterscheidet sich
git status test_data/                                 # Quelle unverändert
```

Erwartet:

- Der Bericht zeigt die erhaltenen Bereiche (Konfigurationsblock, Partitionstabelle) und endet mit „Auswertung vorher = nachher: ja“.
- Die Anwendung zeigt für `/tmp/scrubbed/drive56.dhd` dieselben Partitionen wie für das Original.

## H. Analyse-Log

Keine Änderung an `src/`. Prüfen mit `git diff --stat src/`: Die Ausgabe ist leer (FR-035).
